"""
Project related MCP tools for Redmine integration.

This module implements MCP tools for managing Redmine projects including
listing and retrieving project information.
"""

import logging
from typing import Any, Dict, List, Optional

from mcp.types import Tool
from mcp.types import TextContent
from pydantic import BaseModel, Field, ValidationError

from ..redmine_client import RedmineClient, RedmineClientError
from ..errors import handle_tool_error


logger = logging.getLogger(__name__)


class ListProjectsArgs(BaseModel):
    """Arguments for list_projects tool."""
    
    limit: int = Field(default=25, description="Maximum number of results (1-100)")
    offset: int = Field(default=0, description="Result offset for pagination")


class GetProjectArgs(BaseModel):
    """Arguments for get_project tool."""
    
    project_id: str = Field(..., description="Project ID (number) or identifier (string)")


def get_project_tools() -> List[Tool]:
    """Get all project-related MCP tools."""
    
    return [
        Tool(
            name="list_projects",
            description="List all accessible Redmine projects with pagination",
            inputSchema=ListProjectsArgs.model_json_schema()
        ),
        Tool(
            name="get_project",
            description="Get detailed information about a specific Redmine project",
            inputSchema=GetProjectArgs.model_json_schema()
        )
    ]


async def handle_list_projects(client: RedmineClient, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    Handle list_projects tool call.
    
    Args:
        client: Redmine client instance
        arguments: Tool arguments
        
    Returns:
        List of TextContent with project list results
    """
    try:
        # Validate arguments
        args = ListProjectsArgs(**arguments)
        
        # Get projects from Redmine
        projects = client.get_projects(limit=args.limit, offset=args.offset)
        
        # Format response
        if not projects:
            return [TextContent(
                type="text",
                text="No projects found or no access to projects."
            )]
        
        # Build project list text
        result_lines = [f"Found {len(projects)} projects:"]
        result_lines.append("")
        
        for project in projects:
            status_text = "Active" if project.status == 1 else "Closed"
            result_lines.append(
                f"ID: {project.id} | {project.name} ({project.identifier})\n"
                f"  Status: {status_text}\n"
                f"  Created: {project.created_on.strftime('%Y-%m-%d')}"
            )
            if project.description:
                # Truncate long descriptions
                desc = project.description[:100] + "..." if len(project.description) > 100 else project.description
                result_lines.append(f"  Description: {desc}")
            result_lines.append("")
        
        return [TextContent(
            type="text",
            text="\n".join(result_lines)
        )]
        
    except Exception as e:
        return handle_tool_error(e, "list_projects", arguments)


async def handle_get_project(client: RedmineClient, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    Handle get_project tool call.
    
    Args:
        client: Redmine client instance
        arguments: Tool arguments
        
    Returns:
        List of TextContent with project details
    """
    try:
        # Validate arguments
        args = GetProjectArgs(**arguments)
        
        # Try to convert to int if it's a numeric string, otherwise use as identifier
        project_id = args.project_id
        try:
            project_id = int(args.project_id)
        except ValueError:
            # Keep as string identifier
            pass
        
        # Get project from Redmine
        project = client.get_project(project_id)
        
        # Format detailed response
        status_text = "Active" if project.status == 1 else "Closed"
        
        result_lines = [
            f"Project: {project.name}",
            f"ID: {project.id}",
            f"Identifier: {project.identifier}",
            f"Status: {status_text}",
            f"Created: {project.created_on.strftime('%Y-%m-%d %H:%M')}"
        ]
        
        if project.description:
            result_lines.extend([
                "",
                "Description:",
                project.description
            ])
        
        return [TextContent(
            type="text",
            text="\n".join(result_lines)
        )]
        
    except Exception as e:
        return handle_tool_error(e, "get_project", arguments)