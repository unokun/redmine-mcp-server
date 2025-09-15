"""
Unit tests for MCP server core.

Tests the RedmineMCPServer class and its integration with MCP protocol.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
import asyncio

from redmine_mcp_server.server import RedmineMCPServer
from redmine_mcp_server.config import RedmineConfig
from redmine_mcp_server.redmine_client import RedmineClient


@pytest.fixture
def config():
    """Create a test configuration."""
    return RedmineConfig(
        url="https://test.redmine.com",
        api_key="test_api_key_1234567890",
        timeout=30
    )


@pytest.fixture
def server(config):
    """Create a RedmineMCPServer instance."""
    return RedmineMCPServer(config)


class TestRedmineMCPServerInitialization:
    """Test cases for RedmineMCPServer initialization."""
    
    def test_server_initialization_with_config(self, config):
        """Test server initialization with provided config."""
        server = RedmineMCPServer(config)
        
        assert server.config == config
        assert isinstance(server.redmine_client, RedmineClient)
        assert server.redmine_client.config == config
    
    @patch('redmine_mcp_server.server.get_config')
    def test_server_initialization_without_config(self, mock_get_config):
        """Test server initialization without provided config."""
        mock_config = RedmineConfig(
            url="https://mock.redmine.com",
            api_key="mock_api_key_1234567890"
        )
        mock_get_config.return_value = mock_config
        
        server = RedmineMCPServer()
        
        assert server.config == mock_config
        assert isinstance(server.redmine_client, RedmineClient)
        mock_get_config.assert_called_once()
    
    def test_server_has_required_attributes(self, server):
        """Test that server has all required attributes."""
        assert hasattr(server, 'config')
        assert hasattr(server, 'redmine_client')
        assert hasattr(server, 'server')
        assert hasattr(server, 'tool_handlers')
        assert hasattr(server, 'error_handler')
        assert hasattr(server, 'logging_manager')


class TestServerConfiguration:
    """Test cases for server configuration and setup."""
    
    @patch('redmine_mcp_server.server.LoggingManager')
    @patch('redmine_mcp_server.server.ErrorHandler')
    def test_server_components_initialization(self, mock_error_handler, mock_logging_manager, config):
        """Test that server components are properly initialized."""
        server = RedmineMCPServer(config)
        
        # Verify logging manager was initialized
        mock_logging_manager.assert_called_once_with(config.log_level)
        
        # Verify error handler was initialized
        mock_error_handler.assert_called_once()
    
    @patch('redmine_mcp_server.server.get_all_tools')
    @patch('redmine_mcp_server.server.get_tool_handlers')
    def test_tools_initialization(self, mock_get_tool_handlers, mock_get_all_tools, server):
        """Test that tools are properly initialized."""
        mock_tools = [Mock(), Mock()]
        mock_handlers = {'tool1': Mock(), 'tool2': Mock()}
        
        mock_get_all_tools.return_value = mock_tools
        mock_get_tool_handlers.return_value = mock_handlers
        
        # Re-initialize server to trigger tool setup
        server._setup_tools()
        
        mock_get_all_tools.assert_called_once()
        mock_get_tool_handlers.assert_called_once()


class TestServerLifecycle:
    """Test cases for server lifecycle management."""
    
    @pytest.mark.asyncio
    async def test_server_startup(self, server):
        """Test server startup process."""
        with patch.object(server, '_validate_connection') as mock_validate, \
             patch.object(server, '_setup_tools') as mock_setup_tools, \
             patch.object(server.logging_manager, 'setup_logging') as mock_setup_logging:
            
            mock_validate.return_value = True
            
            await server.startup()
            
            mock_setup_logging.assert_called_once()
            mock_validate.assert_called_once()
            mock_setup_tools.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_server_startup_connection_failure(self, server):
        """Test server startup with connection failure."""
        with patch.object(server, '_validate_connection') as mock_validate, \
             patch.object(server.logging_manager, 'setup_logging'):
            
            mock_validate.side_effect = Exception("Connection failed")
            
            with pytest.raises(Exception, match="Connection failed"):
                await server.startup()
    
    @pytest.mark.asyncio
    async def test_server_shutdown(self, server):
        """Test server shutdown process."""
        with patch.object(server.logging_manager, 'cleanup') as mock_cleanup:
            await server.shutdown()
            mock_cleanup.assert_called_once()


class TestConnectionValidation:
    """Test cases for connection validation."""
    
    @pytest.mark.asyncio
    async def test_validate_connection_success(self, server):
        """Test successful connection validation."""
        with patch.object(server.redmine_client, 'validate_connection') as mock_validate:
            mock_validate.return_value = True
            
            result = await server._validate_connection()
            
            assert result is True
            mock_validate.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_validate_connection_failure(self, server):
        """Test connection validation failure."""
        from redmine_mcp_server.redmine_client import RedmineAuthenticationError
        
        with patch.object(server.redmine_client, 'validate_connection') as mock_validate:
            mock_validate.side_effect = RedmineAuthenticationError("Invalid API key")
            
            with pytest.raises(RedmineAuthenticationError):
                await server._validate_connection()


class TestToolHandling:
    """Test cases for MCP tool handling."""
    
    @pytest.mark.asyncio
    async def test_list_tools(self, server):
        """Test listing available tools."""
        mock_tools = [
            Mock(name="list_issues", description="List Redmine issues"),
            Mock(name="create_issue", description="Create a new issue")
        ]
        
        with patch.object(server, 'tools', mock_tools):
            result = await server.list_tools()
            
            assert len(result.tools) == 2
            assert result.tools[0].name == "list_issues"
            assert result.tools[1].name == "create_issue"
    
    @pytest.mark.asyncio
    async def test_call_tool_success(self, server):
        """Test successful tool call."""
        mock_handler = AsyncMock()
        mock_handler.return_value = [Mock(text="Tool executed successfully")]
        
        mock_request = Mock()
        mock_request.name = "list_issues"
        mock_request.arguments = {"project_id": 1}
        
        with patch.object(server, 'tool_handlers', {"list_issues": mock_handler}):
            result = await server.call_tool(mock_request)
            
            assert result.content[0].text == "Tool executed successfully"
            mock_handler.assert_called_once_with(server.redmine_client, mock_request.arguments)
    
    @pytest.mark.asyncio
    async def test_call_tool_not_found(self, server):
        """Test calling a non-existent tool."""
        mock_request = Mock()
        mock_request.name = "nonexistent_tool"
        mock_request.arguments = {}
        
        with patch.object(server, 'tool_handlers', {}):
            result = await server.call_tool(mock_request)
            
            assert len(result.content) == 1
            assert "Tool not found" in result.content[0].text
    
    @pytest.mark.asyncio
    async def test_call_tool_error_handling(self, server):
        """Test tool call error handling."""
        mock_handler = AsyncMock()
        mock_handler.side_effect = Exception("Tool execution failed")
        
        mock_request = Mock()
        mock_request.name = "list_issues"
        mock_request.arguments = {}
        
        with patch.object(server, 'tool_handlers', {"list_issues": mock_handler}), \
             patch.object(server.error_handler, 'handle_tool_error') as mock_error_handler:
            
            mock_error_handler.return_value = [Mock(text="Error handled")]
            
            result = await server.call_tool(mock_request)
            
            assert result.content[0].text == "Error handled"
            mock_error_handler.assert_called_once()


class TestServerIntegration:
    """Test cases for server integration with MCP protocol."""
    
    @pytest.mark.asyncio
    async def test_server_run_integration(self, server):
        """Test server run method integration."""
        with patch('redmine_mcp_server.server.Server') as mock_server_class, \
             patch.object(server, 'startup') as mock_startup, \
             patch.object(server, 'shutdown') as mock_shutdown:
            
            mock_server_instance = Mock()
            mock_server_class.return_value = mock_server_instance
            mock_server_instance.run.return_value = AsyncMock()
            
            # Mock the run method to avoid actual server execution
            async def mock_run():
                await mock_startup()
                # Simulate server running
                await asyncio.sleep(0.01)
                await mock_shutdown()
            
            mock_server_instance.run = mock_run
            
            await server.run()
            
            mock_startup.assert_called_once()
            mock_shutdown.assert_called_once()
    
    def test_server_mcp_configuration(self, server):
        """Test MCP server configuration."""
        with patch('redmine_mcp_server.server.Server') as mock_server_class:
            mock_server_instance = Mock()
            mock_server_class.return_value = mock_server_instance
            
            # Initialize server components
            server._setup_mcp_server()
            
            # Verify server was created with correct parameters
            mock_server_class.assert_called_once()
            call_args = mock_server_class.call_args
            
            # Check that server name and version are set
            assert "redmine-mcp-server" in str(call_args)


class TestErrorHandling:
    """Test cases for server error handling."""
    
    @pytest.mark.asyncio
    async def test_server_handles_startup_errors(self, server):
        """Test server handles startup errors gracefully."""
        with patch.object(server.redmine_client, 'validate_connection') as mock_validate, \
             patch.object(server.error_handler, 'handle_startup_error') as mock_error_handler:
            
            mock_validate.side_effect = Exception("Startup failed")
            mock_error_handler.return_value = None
            
            with pytest.raises(Exception, match="Startup failed"):
                await server.startup()
            
            mock_error_handler.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_server_handles_tool_errors(self, server):
        """Test server handles tool execution errors."""
        mock_handler = AsyncMock()
        mock_handler.side_effect = ValueError("Invalid arguments")
        
        mock_request = Mock()
        mock_request.name = "test_tool"
        mock_request.arguments = {"invalid": "args"}
        
        with patch.object(server, 'tool_handlers', {"test_tool": mock_handler}), \
             patch.object(server.error_handler, 'handle_tool_error') as mock_error_handler:
            
            mock_error_handler.return_value = [Mock(text="Validation error handled")]
            
            result = await server.call_tool(mock_request)
            
            assert result.content[0].text == "Validation error handled"
            mock_error_handler.assert_called_once()
            
            # Verify the error was a ValueError
            error_call_args = mock_error_handler.call_args[0]
            assert isinstance(error_call_args[0], ValueError)


class TestServerConfiguration:
    """Test cases for server configuration management."""
    
    def test_server_uses_config_timeout(self, config):
        """Test that server uses configuration timeout."""
        server = RedmineMCPServer(config)
        assert server.redmine_client.config.timeout == 30
    
    def test_server_uses_config_log_level(self, config):
        """Test that server uses configuration log level."""
        config.log_level = "DEBUG"
        server = RedmineMCPServer(config)
        assert server.config.log_level == "DEBUG"
    
    def test_server_config_validation(self):
        """Test server configuration validation."""
        # Test with invalid config
        with pytest.raises(ValueError):
            invalid_config = RedmineConfig(
                url="",  # Invalid empty URL
                api_key="test_key"
            )
            RedmineMCPServer(invalid_config)