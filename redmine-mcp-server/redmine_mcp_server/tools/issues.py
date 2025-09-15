"""
Issue (Ticket) related MCP tools for Redmine integration.

This module implements MCP tools for managing Redmine issues including
listing, retrieving, creating, and updating issues.
"""

import logging
from typing import Any, Dict, List, Optional
from datetime import date

from mcp.types import Tool
from mcp.types import TextContent
from pydantic import BaseModel, Field, ValidationError

from ..redmine_client import RedmineClient, RedmineClientError
from ..models import IssueFilter, CreateIssueRequest, UpdateIssueRequest
from ..errors import handle_tool_error


logger = logging.getLogger(__name__)


class ListIssuesArgs(BaseModel):
    """Arguments for list_issues tool."""
    
    project_id: Optional[int] = Field(None, description="Filter by project ID")
    status_id: Optional[int] = Field(None, description="Filter by status ID")
    assigned_to_id: Optional[int] = Field(None, description="Filter by assignee ID")
    author_id: Optional[int] = Field(None, description="Filter by author ID")
    priority_id: Optional[int] = Field(None, description="Filter by priority ID")
    subject: Optional[str] = Field(None, description="Filter by subject (contains search)")
    limit: int = Field(default=25, description="Maximum number of results (1-100)")
    offset: int = Field(default=0, description="Result offset for pagination")


class GetIssueArgs(BaseModel):
    """Arguments for get_issue tool."""
    
    issue_id: int = Field(..., description="Issue ID to retrieve")


class CreateIssueArgs(BaseModel):
    """Arguments for create_issue tool."""
    
    project_id: int = Field(..., description="Project ID where issue will be created")
    subject: str = Field(..., description="Issue subject/title")
    description: str = Field(default="", description="Issue description")
    status_id: Optional[int] = Field(None, description="Status ID (optional)")
    priority_id: Optional[int] = Field(None, description="Priority ID (optional)")
    assigned_to_id: Optional[int] = Field(None, description="Assignee user ID (optional)")
    due_date: Optional[str] = Field(None, description="Due date in YYYY-MM-DD format (optional)")
    estimated_hours: Optional[float] = Field(None, description="Estimated hours (optional)")
    done_ratio: int = Field(default=0, description="Completion percentage 0-100")


class UpdateIssueArgs(BaseModel):
    """Arguments for update_issue tool."""
    
    issue_id: int = Field(..., description="Issue ID to update")
    subject: Optional[str] = Field(None, description="New issue subject/title")
    description: Optional[str] = Field(None, description="New issue description")
    status_id: Optional[int] = Field(None, description="New status ID")
    priority_id: Optional[int] = Field(None, description="New priority ID")
    assigned_to_id: Optional[int] = Field(None, description="New assignee user ID")
    due_date: Optional[str] = Field(None, description="New due date in YYYY-MM-DD format")
    estimated_hours: Optional[float] = Field(None, description="New estimated hours")
    done_ratio: Optional[int] = Field(None, description="New completion percentage 0-100")
    notes: Optional[str] = Field(None, description="Update notes/comments")


def get_issue_tools() -> List[Tool]:
    """Get all issue-related MCP tools."""
    
    return [
        Tool(
            name="list_issues",
            description="List Redmine issues with optional filtering and pagination",
            inputSchema=ListIssuesArgs.model_json_schema()
        ),
        Tool(
            name="get_issue",
            description="Get detailed information about a specific Redmine issue",
            inputSchema=GetIssueArgs.model_json_schema()
        ),
        Tool(
            name="create_issue",
            description="Create a new Redmine issue in a project",
            inputSchema=CreateIssueArgs.model_json_schema()
        ),
        Tool(
            name="update_issue",
            description="Update an existing Redmine issue",
            inputSchema=UpdateIssueArgs.model_json_schema()
        )
    ]


async def handle_list_issues(client: RedmineClient, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    Handle list_issues tool call.
    
    Args:
        client: Redmine client instance
        arguments: Tool arguments
        
    Returns:
        List of TextContent with issue list results
    """
    try:
        # Validate arguments
        args = ListIssuesArgs(**arguments)
        
        # Create filter object
        filters = IssueFilter(
            project_id=args.project_id,
            status_id=args.status_id,
            assigned_to_id=args.assigned_to_id,
            author_id=args.author_id,
            priority_id=args.priority_id,
            subject=args.subject,
            limit=args.limit,
            offset=args.offset
        )
        
        # Get issues from Redmine
        issues = client.get_issues(filters)
        
        # Format response
        if not issues:
            return [TextContent(
                type="text",
                text="No issues found matching the specified criteria."
            )]
        
        # Build issue list text
        result_lines = [f"Found {len(issues)} issues:"]
        result_lines.append("")
        
        for issue in issues:
            assignee_name = issue.assignee.full_name if issue.assignee else "Unassigned"
            result_lines.append(
                f"#{issue.id}: {issue.subject}\n"
                f"  Project: {issue.project.name}\n"
                f"  Status: {issue.status['name']}\n"
                f"  Priority: {issue.priority['name']}\n"
                f"  Assignee: {assignee_name}\n"
                f"  Created: {issue.created_on.strftime('%Y-%m-%d %H:%M')}\n"
                f"  Updated: {issue.updated_on.strftime('%Y-%m-%d %H:%M')}"
            )
            if issue.due_date:
                result_lines.append(f"  Due: {issue.due_date}")
            result_lines.append("")
        
        return [TextContent(
            type="text",
            text="\n".join(result_lines)
        )]
        
    except Exception as e:
        return handle_tool_error(e, "list_issues", arguments)


async def handle_get_issue(client: RedmineClient, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    Handle get_issue tool call.
    
    Args:
        client: Redmine client instance
        arguments: Tool arguments
        
    Returns:
        List of TextContent with issue details
    """
    try:
        # Validate arguments
        args = GetIssueArgs(**arguments)
        
        # Get issue from Redmine
        issue = client.get_issue(args.issue_id)
        
        # Format detailed response
        assignee_name = issue.assignee.full_name if issue.assignee else "Unassigned"
        author_name = issue.author.full_name if issue.author else "Unknown"
        
        result_lines = [
            f"Issue #{issue.id}: {issue.subject}",
            f"Project: {issue.project.name} ({issue.project.identifier})",
            f"Status: {issue.status['name']}",
            f"Priority: {issue.priority['name']}",
            f"Assignee: {assignee_name}",
            f"Author: {author_name}",
            f"Created: {issue.created_on.strftime('%Y-%m-%d %H:%M')}",
            f"Updated: {issue.updated_on.strftime('%Y-%m-%d %H:%M')}",
            f"Progress: {issue.done_ratio}%"
        ]
        
        if issue.due_date:
            result_lines.append(f"Due Date: {issue.due_date}")
        
        if issue.estimated_hours:
            result_lines.append(f"Estimated Hours: {issue.estimated_hours}")
            
        if issue.spent_hours:
            result_lines.append(f"Spent Hours: {issue.spent_hours}")
        
        if issue.description:
            result_lines.extend([
                "",
                "Description:",
                issue.description
            ])
        
        if issue.custom_fields:
            result_lines.extend([
                "",
                "Custom Fields:"
            ])
            for field in issue.custom_fields:
                if field.get('value'):
                    result_lines.append(f"  {field['name']}: {field['value']}")
        
        return [TextContent(
            type="text",
            text="\n".join(result_lines)
        )]
        
    except Exception as e:
        return handle_tool_error(e, "get_issue", arguments)


async def handle_create_issue(client: RedmineClient, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    Handle create_issue tool call.
    
    Args:
        client: Redmine client instance
        arguments: Tool arguments
        
    Returns:
        List of TextContent with creation results
    """
    try:
        # Validate arguments
        args = CreateIssueArgs(**arguments)
        
        # Parse due_date if provided
        due_date = None
        if args.due_date:
            try:
                due_date = date.fromisoformat(args.due_date)
            except ValueError:
                return [TextContent(
                    type="text",
                    text=f"Invalid due_date format. Use YYYY-MM-DD format."
                )]
        
        # Create request object
        request = CreateIssueRequest(
            project_id=args.project_id,
            subject=args.subject,
            description=args.description,
            status_id=args.status_id,
            priority_id=args.priority_id,
            assigned_to_id=args.assigned_to_id,
            due_date=due_date,
            estimated_hours=args.estimated_hours,
            done_ratio=args.done_ratio
        )
        
        # Create issue in Redmine
        issue = client.create_issue(request)
        
        # Format success response
        assignee_name = issue.assignee.full_name if issue.assignee else "Unassigned"
        
        result_lines = [
            f"Successfully created issue #{issue.id}",
            f"Subject: {issue.subject}",
            f"Project: {issue.project.name}",
            f"Status: {issue.status['name']}",
            f"Priority: {issue.priority['name']}",
            f"Assignee: {assignee_name}",
            f"Created: {issue.created_on.strftime('%Y-%m-%d %H:%M')}"
        ]
        
        if issue.due_date:
            result_lines.append(f"Due Date: {issue.due_date}")
            
        if issue.estimated_hours:
            result_lines.append(f"Estimated Hours: {issue.estimated_hours}")
        
        return [TextContent(
            type="text",
            text="\n".join(result_lines)
        )]
        
    except Exception as e:
        return handle_tool_error(e, "create_issue", arguments)


async def handle_update_issue(client: RedmineClient, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    Handle update_issue tool call.
    
    Args:
        client: Redmine client instance
        arguments: Tool arguments
        
    Returns:
        List of TextContent with update results
    """
    try:
        # Validate arguments
        args = UpdateIssueArgs(**arguments)
        
        # Parse due_date if provided
        due_date = None
        if args.due_date:
            try:
                due_date = date.fromisoformat(args.due_date)
            except ValueError:
                return [TextContent(
                    type="text",
                    text=f"Invalid due_date format. Use YYYY-MM-DD format."
                )]
        
        # Create request object
        request = UpdateIssueRequest(
            subject=args.subject,
            description=args.description,
            status_id=args.status_id,
            priority_id=args.priority_id,
            assigned_to_id=args.assigned_to_id,
            due_date=due_date,
            estimated_hours=args.estimated_hours,
            done_ratio=args.done_ratio,
            notes=args.notes
        )
        
        # Update issue in Redmine
        issue = client.update_issue(args.issue_id, request)
        
        # Format success response
        assignee_name = issue.assignee.full_name if issue.assignee else "Unassigned"
        
        result_lines = [
            f"Successfully updated issue #{issue.id}",
            f"Subject: {issue.subject}",
            f"Project: {issue.project.name}",
            f"Status: {issue.status['name']}",
            f"Priority: {issue.priority['name']}",
            f"Assignee: {assignee_name}",
            f"Progress: {issue.done_ratio}%",
            f"Updated: {issue.updated_on.strftime('%Y-%m-%d %H:%M')}"
        ]
        
        if issue.due_date:
            result_lines.append(f"Due Date: {issue.due_date}")
            
        if issue.estimated_hours:
            result_lines.append(f"Estimated Hours: {issue.estimated_hours}")
            
        if issue.spent_hours:
            result_lines.append(f"Spent Hours: {issue.spent_hours}")
        
        return [TextContent(
            type="text",
            text="\n".join(result_lines)
        )]
        
    except Exception as e:
        return handle_tool_error(e, "update_issue", arguments)