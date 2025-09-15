"""
MCP Server core implementation for Redmine integration.

This module implements the main MCP server that provides tools for interacting
with Redmine through the Model Context Protocol.
"""

import asyncio
import logging
import sys
import time
from typing import Any, Dict, List, Optional

from mcp import ClientSession, StdioServerParameters
from mcp.server import NotificationOptions, Server
from mcp.server.models import InitializationOptions
from mcp.types import (
    CallToolRequest,
    CallToolResult,
    ListToolsRequest,
    ListToolsResult,
    TextContent
)

from .config import get_config, RedmineConfig
from .redmine_client import RedmineClient, RedmineClientError
from .tools import get_all_tools, get_tool_handlers
from .errors import ErrorHandler, LoggingManager, handle_tool_error


logger = logging.getLogger(__name__)


class RedmineMCPServer:
    """
    MCP Server for Redmine integration.
    
    This server provides MCP tools for managing Redmine issues, projects,
    users, and time entries through the Model Context Protocol.
    """
    
    def __init__(self, config: Optional[RedmineConfig] = None):
        """
        Initialize the Redmine MCP server.
        
        Args:
            config: Optional Redmine configuration. If not provided, loads from environment.
        """
        self.config = config or get_config()
        self.redmine_client = RedmineClient(self.config)
        self.server = Server("redmine-mcp-server")
        self.tool_handlers = get_tool_handlers()
        self.error_handler = ErrorHandler()
        
        # Setup server handlers
        self._setup_handlers()
        
        logger.info("Redmine MCP Server initialized")
        logger.debug(f"Server configuration: URL={self.config.url}, Timeout={self.config.timeout}s")
    
    def _setup_handlers(self):
        """Setup MCP server request handlers."""
        
        @self.server.list_tools()
        async def handle_list_tools() -> ListToolsResult:
            """Handle list_tools request."""
            try:
                tools = get_all_tools()
                logger.info(f"Listed {len(tools)} available tools")
                return ListToolsResult(tools=tools)
            except Exception as e:
                logger.error(f"Error listing tools: {e}")
                raise
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> CallToolResult:
            """Handle call_tool request."""
            start_time = time.time()
            
            try:
                logger.debug(f"Starting tool call: {name}")
                LoggingManager.log_tool_call(logger, name, arguments, success=False)  # Log start
                
                # Check if tool exists
                if name not in self.tool_handlers:
                    mcp_error = self.error_handler.handle_unknown_tool_error(name)
                    return CallToolResult(
                        content=mcp_error.to_text_content(),
                        isError=True
                    )
                
                # Get tool handler
                handler = self.tool_handlers[name]
                
                # Call the tool handler
                result_content = await handler(self.redmine_client, arguments)
                
                # Log successful execution
                execution_time = time.time() - start_time
                LoggingManager.log_tool_call(
                    logger, name, arguments, 
                    success=True, execution_time=execution_time
                )
                
                return CallToolResult(content=result_content)
                
            except Exception as e:
                # Handle all errors through centralized error handler
                execution_time = time.time() - start_time
                LoggingManager.log_tool_call(
                    logger, name, arguments, 
                    success=False, error=e, execution_time=execution_time
                )
                
                error_content = handle_tool_error(e, name, arguments)
                return CallToolResult(
                    content=error_content,
                    isError=True
                )
    
    async def validate_connection(self) -> bool:
        """
        Validate connection to Redmine server.
        
        Returns:
            bool: True if connection is valid
        """
        try:
            logger.info("Validating Redmine connection...")
            result = self.redmine_client.validate_connection()
            if result:
                logger.info("Redmine connection validation successful")
            else:
                logger.error("Redmine connection validation failed")
            return result
        except Exception as e:
            mcp_error = self.error_handler.handle_redmine_error(e, "connection validation")
            logger.error(f"Connection validation failed: {mcp_error.message}")
            return False
    
    async def run(self, transport_type: str = "stdio"):
        """
        Run the MCP server.
        
        Args:
            transport_type: Transport type ("stdio" or other supported types)
        """
        if transport_type == "stdio":
            await self._run_stdio()
        else:
            raise ValueError(f"Unsupported transport type: {transport_type}")
    
    async def _run_stdio(self):
        """Run server with stdio transport."""
        try:
            logger.info("Starting Redmine MCP Server with stdio transport")
            logger.debug(f"Server configuration: {self.config.url}")
            
            # Validate connection on startup
            if not await self.validate_connection():
                logger.error("Failed to validate Redmine connection on startup")
                logger.error("Please check your REDMINE_URL and REDMINE_API_KEY environment variables")
                sys.exit(1)
            
            logger.info("Redmine connection validated successfully")
            
            # Get server info for logging
            try:
                server_info = self.redmine_client.get_server_info()
                logger.info(f"Connected to Redmine as user: {server_info['current_user']['login']}")
            except Exception as e:
                logger.warning(f"Could not retrieve server info: {e}")
            
            # Run the server
            async with self.server.run_stdio() as (read_stream, write_stream):
                logger.info("MCP Server is running and ready to accept requests")
                logger.debug("Available tools: " + ", ".join(self.tool_handlers.keys()))
                
                await self.server.run(
                    read_stream,
                    write_stream,
                    InitializationOptions(
                        server_name="redmine-mcp-server",
                        server_version="0.1.0",
                        capabilities=self.server.get_capabilities(
                            notification_options=NotificationOptions(),
                            experimental_capabilities={}
                        )
                    )
                )
                
        except KeyboardInterrupt:
            logger.info("Server shutdown requested by user")
        except Exception as e:
            mcp_error = self.error_handler.handle_unexpected_error(e, "server startup")
            logger.critical(f"Critical server error: {mcp_error.message}")
            raise


def setup_logging(log_level: str = "INFO", include_debug_info: bool = False):
    """
    Setup logging configuration using the centralized logging manager.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        include_debug_info: Whether to include debug information in logs
    """
    LoggingManager.setup_logging(
        log_level=log_level,
        logger_name="redmine_mcp_server",
        include_debug_info=include_debug_info
    )


async def main():
    """Main entry point for the MCP server."""
    try:
        # Load configuration
        config = get_config()
        
        # Setup logging with debug info if log level is DEBUG
        include_debug = config.log_level.upper() == "DEBUG"
        setup_logging(config.log_level, include_debug_info=include_debug)
        
        logger.info("Starting Redmine MCP Server")
        logger.info(f"Redmine URL: {config.url}")
        logger.info(f"Log level: {config.log_level}")
        logger.info(f"Timeout: {config.timeout}s")
        
        if config.default_project:
            logger.info(f"Default project: {config.default_project}")
        
        if include_debug:
            logger.debug("Debug logging enabled - detailed information will be logged")
        
        # Create and run server
        server = RedmineMCPServer(config)
        await server.run()
        
    except Exception as e:
        logger.error(f"Failed to start server: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())