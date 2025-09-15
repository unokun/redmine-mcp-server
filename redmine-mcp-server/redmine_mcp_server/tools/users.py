"""
User related MCP tools for Redmine integration.

This module implements MCP tools for managing Redmine users including
searching users and retrieving user information.
"""

import logging
from typing import Any, Dict, List, Optional

from mcp.types import Tool
from mcp.types import TextContent
from pydantic import BaseModel, Field, ValidationError

from ..redmine_client import RedmineClient, RedmineClientError
from ..errors import handle_tool_error


logger = logging.getLogger(__name__)


class SearchUsersArgs(BaseModel):
    """Arguments for search_users tool."""
    
    query: str = Field(..., description="Search query (name, login, or email)")
    limit: int = Field(default=25, description="Maximum number of results (1-100)")
    offset: int = Field(default=0, description="Result offset for pagination")


class GetUserArgs(BaseModel):
    """Arguments for get_user tool."""
    
    user_id: int = Field(..., description="User ID to retrieve")


class GetCurrentUserArgs(BaseModel):
    """Arguments for get_current_user tool."""
    pass  # No arguments needed


def get_user_tools() -> List[Tool]:
    """Get all user-related MCP tools."""
    
    return [
        Tool(
            name="search_users",
            description="Search Redmine users by name, login, or email",
            inputSchema=SearchUsersArgs.model_json_schema()
        ),
        Tool(
            name="get_user",
            description="Get detailed information about a specific Redmine user",
            inputSchema=GetUserArgs.model_json_schema()
        ),
        Tool(
            name="get_current_user",
            description="Get information about the currently authenticated user",
            inputSchema=GetCurrentUserArgs.model_json_schema()
        )
    ]


async def handle_search_users(client: RedmineClient, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    Handle search_users tool call.
    
    Args:
        client: Redmine client instance
        arguments: Tool arguments
        
    Returns:
        List of TextContent with user search results
    """
    try:
        # Validate arguments
        args = SearchUsersArgs(**arguments)
        
        # Search users in Redmine
        users = client.search_users(query=args.query, limit=args.limit, offset=args.offset)
        
        # Format response
        if not users:
            return [TextContent(
                type="text",
                text=f"No users found matching '{args.query}'."
            )]
        
        # Build user list text
        result_lines = [f"Found {len(users)} users matching '{args.query}':"]
        result_lines.append("")
        
        for user in users:
            result_lines.append(
                f"ID: {user.id} | {user.full_name} ({user.login})\n"
                f"  Email: {user.mail}"
            )
            result_lines.append("")
        
        return [TextContent(
            type="text",
            text="\n".join(result_lines)
        )]
        
    except Exception as e:
        return handle_tool_error(e, "search_users", arguments)


async def handle_get_user(client: RedmineClient, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    Handle get_user tool call.
    
    Args:
        client: Redmine client instance
        arguments: Tool arguments
        
    Returns:
        List of TextContent with user details
    """
    try:
        # Validate arguments
        args = GetUserArgs(**arguments)
        
        # Get user from Redmine
        user = client.get_user(args.user_id)
        
        # Format detailed response
        result_lines = [
            f"User: {user.full_name}",
            f"ID: {user.id}",
            f"Login: {user.login}",
            f"Email: {user.mail}",
            f"First Name: {user.firstname}",
            f"Last Name: {user.lastname}"
        ]
        
        return [TextContent(
            type="text",
            text="\n".join(result_lines)
        )]
        
    except Exception as e:
        return handle_tool_error(e, "get_user", arguments)


async def handle_get_current_user(client: RedmineClient, arguments: Dict[str, Any]) -> List[TextContent]:
    """
    Handle get_current_user tool call.
    
    Args:
        client: Redmine client instance
        arguments: Tool arguments (empty)
        
    Returns:
        List of TextContent with current user details
    """
    try:
        # Validate arguments (should be empty)
        args = GetCurrentUserArgs(**arguments)
        
        # Get current user from Redmine
        user = client.get_current_user()
        
        # Format detailed response
        result_lines = [
            f"Current User: {user.full_name}",
            f"ID: {user.id}",
            f"Login: {user.login}",
            f"Email: {user.mail}",
            f"First Name: {user.firstname}",
            f"Last Name: {user.lastname}"
        ]
        
        return [TextContent(
            type="text",
            text="\n".join(result_lines)
        )]
        
    except Exception as e:
        return handle_tool_error(e, "get_current_user", arguments)