"""
Error handling utilities for Redmine MCP Server.

This module provides centralized error handling, logging, and error response
formatting for the MCP server.
"""

import logging
import traceback
from typing import Any, Dict, List, Optional, Union
from enum import Enum

from mcp.types import TextContent


logger = logging.getLogger(__name__)


class ErrorType(Enum):
    """Error type enumeration for categorizing errors."""
    
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    VALIDATION = "validation"
    NOT_FOUND = "not_found"
    CONNECTION = "connection"
    SERVER_ERROR = "server_error"
    TIMEOUT = "timeout"
    RATE_LIMIT = "rate_limit"
    UNKNOWN = "unknown"


class MCPError(Exception):
    """Base MCP error with structured information."""
    
    def __init__(
        self,
        message: str,
        error_type: ErrorType = ErrorType.UNKNOWN,
        details: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None
    ):
        """
        Initialize MCP error.
        
        Args:
            message: Human-readable error message
            error_type: Type of error for categorization
            details: Additional error details
            original_error: Original exception that caused this error
        """
        super().__init__(message)
        self.message = message
        self.error_type = error_type
        self.details = details or {}
        self.original_error = original_error
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary representation."""
        error_dict = {
            "type": self.error_type.value,
            "message": self.message,
            "details": self.details
        }
        
        if self.original_error:
            error_dict["original_error"] = {
                "type": type(self.original_error).__name__,
                "message": str(self.original_error)
            }
        
        return error_dict
    
    def to_text_content(self) -> List[TextContent]:
        """Convert error to MCP TextContent format."""
        error_text = f"Error ({self.error_type.value}): {self.message}"
        
        if self.details:
            details_text = "\n".join([f"  {k}: {v}" for k, v in self.details.items()])
            error_text += f"\nDetails:\n{details_text}"
        
        return [TextContent(type="text", text=error_text)]


class ErrorHandler:
    """Centralized error handler for the MCP server."""
    
    def __init__(self, logger_name: str = "redmine_mcp_server"):
        """
        Initialize error handler.
        
        Args:
            logger_name: Name of the logger to use
        """
        self.logger = logging.getLogger(logger_name)
    
    def handle_redmine_error(
        self,
        error: Exception,
        operation: str,
        context: Optional[Dict[str, Any]] = None
    ) -> MCPError:
        """
        Handle Redmine-specific errors and convert to MCPError.
        
        Args:
            error: Original exception
            operation: Description of the operation that failed
            context: Additional context information
            
        Returns:
            MCPError: Structured error object
        """
        from .redmine_client import (
            RedmineAuthenticationError,
            RedmineConnectionError,
            RedmineValidationError,
            RedmineNotFoundError,
            RedmineClientError
        )
        
        context = context or {}
        
        # Map Redmine errors to MCP error types
        if isinstance(error, RedmineAuthenticationError):
            error_type = ErrorType.AUTHENTICATION
            message = f"Authentication failed during {operation}"
        elif isinstance(error, RedmineValidationError):
            error_type = ErrorType.VALIDATION
            message = f"Validation error during {operation}"
        elif isinstance(error, RedmineNotFoundError):
            error_type = ErrorType.NOT_FOUND
            message = f"Resource not found during {operation}"
        elif isinstance(error, RedmineConnectionError):
            error_type = ErrorType.CONNECTION
            message = f"Connection error during {operation}"
        elif isinstance(error, RedmineClientError):
            error_type = ErrorType.SERVER_ERROR
            message = f"Server error during {operation}"
        else:
            error_type = ErrorType.UNKNOWN
            message = f"Unexpected error during {operation}"
        
        # Add original error message to details
        details = {
            "operation": operation,
            "original_message": str(error),
            **context
        }
        
        mcp_error = MCPError(
            message=message,
            error_type=error_type,
            details=details,
            original_error=error
        )
        
        # Log the error with appropriate level
        if error_type in [ErrorType.AUTHENTICATION, ErrorType.AUTHORIZATION]:
            self.logger.warning(f"{message}: {error}")
        elif error_type in [ErrorType.VALIDATION, ErrorType.NOT_FOUND]:
            self.logger.info(f"{message}: {error}")
        else:
            self.logger.error(f"{message}: {error}", exc_info=True)
        
        return mcp_error
    
    def handle_validation_error(
        self,
        error: Exception,
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> MCPError:
        """
        Handle validation errors from tool arguments.
        
        Args:
            error: Validation error
            tool_name: Name of the tool that failed validation
            arguments: Arguments that failed validation
            
        Returns:
            MCPError: Structured error object
        """
        message = f"Invalid arguments for tool '{tool_name}'"
        details = {
            "tool": tool_name,
            "validation_error": str(error),
            "arguments": arguments
        }
        
        mcp_error = MCPError(
            message=message,
            error_type=ErrorType.VALIDATION,
            details=details,
            original_error=error
        )
        
        self.logger.info(f"Validation error in {tool_name}: {error}")
        return mcp_error
    
    def handle_unknown_tool_error(self, tool_name: str) -> MCPError:
        """
        Handle unknown tool errors.
        
        Args:
            tool_name: Name of the unknown tool
            
        Returns:
            MCPError: Structured error object
        """
        message = f"Unknown tool: {tool_name}"
        details = {"tool": tool_name}
        
        mcp_error = MCPError(
            message=message,
            error_type=ErrorType.NOT_FOUND,
            details=details
        )
        
        self.logger.warning(f"Unknown tool requested: {tool_name}")
        return mcp_error
    
    def handle_unexpected_error(
        self,
        error: Exception,
        operation: str,
        context: Optional[Dict[str, Any]] = None
    ) -> MCPError:
        """
        Handle unexpected errors.
        
        Args:
            error: Unexpected exception
            operation: Description of the operation that failed
            context: Additional context information
            
        Returns:
            MCPError: Structured error object
        """
        context = context or {}
        
        message = f"Unexpected error during {operation}"
        details = {
            "operation": operation,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "traceback": traceback.format_exc(),
            **context
        }
        
        mcp_error = MCPError(
            message=message,
            error_type=ErrorType.UNKNOWN,
            details=details,
            original_error=error
        )
        
        self.logger.error(f"Unexpected error in {operation}: {error}", exc_info=True)
        return mcp_error


class LoggingManager:
    """Manager for logging configuration and utilities."""
    
    @staticmethod
    def setup_logging(
        log_level: str = "INFO",
        logger_name: str = "redmine_mcp_server",
        include_debug_info: bool = False
    ):
        """
        Setup comprehensive logging configuration.
        
        Args:
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            logger_name: Name of the main logger
            include_debug_info: Whether to include debug information in logs
        """
        import sys
        
        # Validate log level
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if log_level.upper() not in valid_levels:
            log_level = "INFO"
        
        # Create formatter
        if include_debug_info:
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s - %(message)s'
            )
        else:
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(getattr(logging, log_level.upper()))
        
        # Clear existing handlers
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # Create console handler
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setLevel(getattr(logging, log_level.upper()))
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
        
        # Set specific logger levels
        main_logger = logging.getLogger(logger_name)
        main_logger.setLevel(getattr(logging, log_level.upper()))
        
        # Reduce noise from external libraries
        logging.getLogger("urllib3").setLevel(logging.WARNING)
        logging.getLogger("requests").setLevel(logging.WARNING)
        logging.getLogger("redminelib").setLevel(logging.WARNING)
        
        # Log the configuration
        main_logger.info(f"Logging configured - Level: {log_level.upper()}")
        if include_debug_info:
            main_logger.debug("Debug information enabled in logs")
    
    @staticmethod
    def get_logger(name: str) -> logging.Logger:
        """
        Get a logger with the specified name.
        
        Args:
            name: Logger name
            
        Returns:
            logging.Logger: Configured logger
        """
        return logging.getLogger(name)
    
    @staticmethod
    def log_tool_call(
        logger: logging.Logger,
        tool_name: str,
        arguments: Dict[str, Any],
        success: bool = True,
        error: Optional[Exception] = None,
        execution_time: Optional[float] = None
    ):
        """
        Log tool call information.
        
        Args:
            logger: Logger to use
            tool_name: Name of the tool
            arguments: Tool arguments
            success: Whether the call was successful
            error: Error if call failed
            execution_time: Execution time in seconds
        """
        # Sanitize arguments for logging (remove sensitive data)
        safe_args = LoggingManager._sanitize_arguments(arguments)
        
        if success:
            message = f"Tool '{tool_name}' executed successfully"
            if execution_time:
                message += f" in {execution_time:.3f}s"
            logger.info(f"{message} - Args: {safe_args}")
        else:
            error_msg = str(error) if error else "Unknown error"
            logger.error(f"Tool '{tool_name}' failed: {error_msg} - Args: {safe_args}")
    
    @staticmethod
    def _sanitize_arguments(arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize arguments for logging by removing sensitive information.
        
        Args:
            arguments: Original arguments
            
        Returns:
            Dict[str, Any]: Sanitized arguments
        """
        sensitive_keys = {"api_key", "password", "token", "secret"}
        
        sanitized = {}
        for key, value in arguments.items():
            if key.lower() in sensitive_keys:
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, str) and len(value) > 100:
                sanitized[key] = value[:100] + "..."
            else:
                sanitized[key] = value
        
        return sanitized


# Global error handler instance
error_handler = ErrorHandler()


def handle_tool_error(
    error: Exception,
    tool_name: str,
    arguments: Dict[str, Any]
) -> List[TextContent]:
    """
    Convenience function to handle tool errors and return TextContent.
    
    Args:
        error: Exception that occurred
        tool_name: Name of the tool
        arguments: Tool arguments
        
    Returns:
        List[TextContent]: Error response content
    """
    from .redmine_client import RedmineClientError
    from pydantic import ValidationError
    
    if isinstance(error, ValidationError):
        mcp_error = error_handler.handle_validation_error(error, tool_name, arguments)
    elif isinstance(error, RedmineClientError):
        mcp_error = error_handler.handle_redmine_error(error, f"tool '{tool_name}'", {"arguments": arguments})
    else:
        mcp_error = error_handler.handle_unexpected_error(error, f"tool '{tool_name}'", {"arguments": arguments})
    
    return mcp_error.to_text_content()