"""
MCPツール実装パッケージ

Redmine操作のためのMCPツールを提供します。
"""

from typing import List, Dict, Any, Callable
from mcp.types import Tool
from mcp.types import TextContent

from .issues import (
    get_issue_tools,
    handle_list_issues,
    handle_get_issue,
    handle_create_issue,
    handle_update_issue
)
from .projects import (
    get_project_tools,
    handle_list_projects,
    handle_get_project
)
from .users import (
    get_user_tools,
    handle_search_users,
    handle_get_user,
    handle_get_current_user
)
from .time_entries import (
    get_time_entry_tools,
    handle_create_time_entry,
    handle_list_time_entries,
    handle_get_time_entry
)


def get_all_tools() -> List[Tool]:
    """Get all available MCP tools for Redmine integration."""
    tools = []
    tools.extend(get_issue_tools())
    tools.extend(get_project_tools())
    tools.extend(get_user_tools())
    tools.extend(get_time_entry_tools())
    return tools


def get_tool_handlers() -> Dict[str, Callable]:
    """Get mapping of tool names to their handler functions."""
    return {
        # Issue tools
        "list_issues": handle_list_issues,
        "get_issue": handle_get_issue,
        "create_issue": handle_create_issue,
        "update_issue": handle_update_issue,
        
        # Project tools
        "list_projects": handle_list_projects,
        "get_project": handle_get_project,
        
        # User tools
        "search_users": handle_search_users,
        "get_user": handle_get_user,
        "get_current_user": handle_get_current_user,
        
        # Time entry tools
        "create_time_entry": handle_create_time_entry,
        "list_time_entries": handle_list_time_entries,
        "get_time_entry": handle_get_time_entry
    }


__all__ = [
    "get_all_tools",
    "get_tool_handlers"
]