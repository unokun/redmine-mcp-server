"""
Time Entry related MCP tools for Redmine integration.

This module implements MCP tools for managing Redmine time entries including
creating and listing time entries with filtering capabilities.
"""

import logging
from typing import Any, Dict, List, Optional
from datetime import date

from mcp.types import Tool
from mcp.types import TextContent
from pydantic import BaseModel, Field, ValidationError

from ..redmine_client import RedmineClient, RedmineClientError
from ..models import TimeEntryFilter, CreateTimeEntryRequest
from ..errors import handle_tool_error


logger = logging.getLogger(__name__)


class CreateTimeEntryArgs(BaseModel):
    """Arguments for create_time_entry tool."""
    
    issue_id: Optional[int] = Field(None, description="Issue ID to log time against (optional if project_id provided)")
    project_id: Optional[int] = Field(None, description="Project ID to log time against (optional if issue_id provided)")
    hours: float = Field(..., description="Hours spent (must be positive, max 24)")
    activity_id: int = Field(..., description="Activity type ID")
    comments: str = Field(default="", description="Time entry comments/description")
    spent_on: Optional[str] = Field(None, description="Date when time was spent in YYYY-MM-DD format (defaults to today)")


class ListTimeEntriesArgs(BaseModel):
    """Arguments for list_time_entries tool."""
    
    project_id: Optional[int] = Field(None, description="Filter by project ID")
    issue_id: Optional[int] = Field(None, description="Filter by issue ID")
    user_id: Optional[int] = Field(None, description="Filter by user ID")
    activity_id: Optional[int] = Field(None, description="Filter by activity ID")
    from_date: Optional[str] = Field(None, description="Filter from date in YYYY-MM-DD format")
    to_date: Optional[str] = Field(None, description="Filter to date in YYYY-MM-DD format")
    limit: int = Field(default=25, description="Maximum number of results (1-100)")
    offset: int = Field(default=0, description="Result offset for pagination")


class GetTimeEntryArgs(BaseModel):
    """Arguments for get_time_entry tool."""
    
    time_entry_id: int = Field(..., description="Time entry ID to retrieve")


def get_time_entry_tools() -> List[Tool]:
    """Get all time entry-related MCP tools."""
    
    return [
        Tool(
            name="create_time_entry",
            description="Create a new time entry in Redmine for an issue or project",
            inputSchema=CreateTimeEntryArgs.model_json_schema()
        ),
        Tool(
            name="list_time_entries",
            description="List Redmine time entries with optional filtering and pagination",
            inputSchema=ListTimeEntriesArgs.model_json_schema()
        ),
        Tool(
            name="get_time_entry",
            description="Get detailed information about a specific time entry",
            inputSchema=GetTimeEntryArgs.model_json_schema()
        )
    ]


async def handle_create_time_entry(client: RedmineClient, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    Handle create_time_entry tool call.
    
    Args:
        client: Redmine client instance
        arguments: Tool arguments
        
    Returns:
        List of TextContent with creation results
    """
    try:
        # Validate arguments
        args = CreateTimeEntryArgs(**arguments)
        
        # Validate that either issue_id or project_id is provided
        if not args.issue_id and not args.project_id:
            return [TextContent(
                type="text",
                text="Either issue_id or project_id must be provided."
            )]
        
        # Parse spent_on date if provided
        spent_on = date.today()  # Default to today
        if args.spent_on:
            try:
                spent_on = date.fromisoformat(args.spent_on)
            except ValueError:
                return [TextContent(
                    type="text",
                    text=f"Invalid spent_on date format. Use YYYY-MM-DD format."
                )]
        
        # Create request object
        request = CreateTimeEntryRequest(
            issue_id=args.issue_id,
            project_id=args.project_id,
            hours=args.hours,
            activity_id=args.activity_id,
            comments=args.comments,
            spent_on=spent_on
        )
        
        # Create time entry in Redmine
        time_entry = client.create_time_entry(request)
        
        # Format success response
        result_lines = [
            f"Successfully created time entry #{time_entry.id}",
            f"Hours: {time_entry.hours}",
            f"Activity: {time_entry.activity['name']}",
            f"User: {time_entry.user.full_name}",
            f"Project: {time_entry.project.name}",
            f"Spent on: {time_entry.spent_on}",
            f"Created: {time_entry.created_on.strftime('%Y-%m-%d %H:%M')}"
        ]
        
        if time_entry.issue:
            result_lines.append(f"Issue: #{time_entry.issue.id} - {time_entry.issue.subject}")
        
        if time_entry.comments:
            result_lines.extend([
                "",
                "Comments:",
                time_entry.comments
            ])
        
        return [TextContent(
            type="text",
            text="\n".join(result_lines)
        )]
        
    except Exception as e:
        return handle_tool_error(e, "create_time_entry", arguments)


async def handle_list_time_entries(client: RedmineClient, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    Handle list_time_entries tool call.
    
    Args:
        client: Redmine client instance
        arguments: Tool arguments
        
    Returns:
        List of TextContent with time entry list results
    """
    try:
        # Validate arguments
        args = ListTimeEntriesArgs(**arguments)
        
        # Parse date filters if provided
        from_date = None
        to_date = None
        
        if args.from_date:
            try:
                from_date = date.fromisoformat(args.from_date)
            except ValueError:
                return [TextContent(
                    type="text",
                    text=f"Invalid from_date format. Use YYYY-MM-DD format."
                )]
        
        if args.to_date:
            try:
                to_date = date.fromisoformat(args.to_date)
            except ValueError:
                return [TextContent(
                    type="text",
                    text=f"Invalid to_date format. Use YYYY-MM-DD format."
                )]
        
        # Create filter object
        filters = TimeEntryFilter(
            project_id=args.project_id,
            issue_id=args.issue_id,
            user_id=args.user_id,
            activity_id=args.activity_id,
            from_date=from_date,
            to_date=to_date,
            limit=args.limit,
            offset=args.offset
        )
        
        # Get time entries from Redmine
        time_entries = client.get_time_entries(filters)
        
        # Format response
        if not time_entries:
            return [TextContent(
                type="text",
                text="No time entries found matching the specified criteria."
            )]
        
        # Calculate total hours
        total_hours = sum(entry.hours for entry in time_entries)
        
        # Build time entry list text
        result_lines = [f"Found {len(time_entries)} time entries (Total: {total_hours} hours):"]
        result_lines.append("")
        
        for entry in time_entries:
            result_lines.append(
                f"#{entry.id}: {entry.hours} hours - {entry.activity['name']}\n"
                f"  User: {entry.user.full_name}\n"
                f"  Project: {entry.project.name}\n"
                f"  Spent on: {entry.spent_on}\n"
                f"  Created: {entry.created_on.strftime('%Y-%m-%d %H:%M')}"
            )
            
            if entry.issue:
                result_lines.append(f"  Issue: #{entry.issue.id} - {entry.issue.subject}")
            
            if entry.comments:
                # Truncate long comments
                comments = entry.comments[:100] + "..." if len(entry.comments) > 100 else entry.comments
                result_lines.append(f"  Comments: {comments}")
            
            result_lines.append("")
        
        return [TextContent(
            type="text",
            text="\n".join(result_lines)
        )]
        
    except Exception as e:
        return handle_tool_error(e, "list_time_entries", arguments)


async def handle_get_time_entry(client: RedmineClient, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    Handle get_time_entry tool call.
    
    Args:
        client: Redmine client instance
        arguments: Tool arguments
        
    Returns:
        List of TextContent with time entry details
    """
    try:
        # Validate arguments
        args = GetTimeEntryArgs(**arguments)
        
        # Get time entry from Redmine
        time_entry = client.get_time_entry(args.time_entry_id)
        
        # Format detailed response
        result_lines = [
            f"Time Entry #{time_entry.id}",
            f"Hours: {time_entry.hours}",
            f"Activity: {time_entry.activity['name']}",
            f"User: {time_entry.user.full_name}",
            f"Project: {time_entry.project.name}",
            f"Spent on: {time_entry.spent_on}",
            f"Created: {time_entry.created_on.strftime('%Y-%m-%d %H:%M')}",
            f"Updated: {time_entry.updated_on.strftime('%Y-%m-%d %H:%M')}"
        ]
        
        if time_entry.issue:
            result_lines.extend([
                f"Issue: #{time_entry.issue.id} - {time_entry.issue.subject}",
                f"Issue Status: {time_entry.issue.status['name']}"
            ])
        
        if time_entry.comments:
            result_lines.extend([
                "",
                "Comments:",
                time_entry.comments
            ])
        
        return [TextContent(
            type="text",
            text="\n".join(result_lines)
        )]
        
    except Exception as e:
        return handle_tool_error(e, "get_time_entry", arguments)