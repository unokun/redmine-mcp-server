"""
Integration tests for the Redmine MCP Server.

These tests verify that the overall system works correctly by testing
the integration between components without requiring a real Redmine server.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, date

from redmine_mcp_server.config import RedmineConfig
from redmine_mcp_server.redmine_client import RedmineClient
from redmine_mcp_server.tools.issues import handle_list_issues, handle_create_issue
from redmine_mcp_server.models import Issue, Project, User


@pytest.fixture
def test_config():
    """Create a test configuration."""
    return RedmineConfig(
        url="https://test.redmine.com",
        api_key="test_api_key_1234567890",
        timeout=30,
        log_level="DEBUG"
    )


@pytest.fixture
def mock_redmine_data():
    """Create mock Redmine data for testing."""
    # Mock project
    project = Project(
        id=1,
        name="Test Project",
        identifier="test-project",
        description="A test project for integration testing",
        status=1,
        created_on=datetime(2023, 1, 1, 12, 0, 0)
    )
    
    # Mock user
    user = User(
        id=1,
        login="testuser",
        firstname="Test",
        lastname="User",
        mail="test@example.com"
    )
    
    # Mock issue
    issue = Issue(
        id=1,
        subject="Integration Test Issue",
        description="This is a test issue for integration testing",
        project=project,
        status={"id": 1, "name": "New"},
        priority={"id": 2, "name": "Normal"},
        assignee=user,
        author=user,
        created_on=datetime(2023, 1, 1, 12, 0, 0),
        updated_on=datetime(2023, 1, 1, 12, 0, 0),
        done_ratio=0
    )
    
    return {
        'project': project,
        'user': user,
        'issue': issue
    }


class TestConfigurationIntegration:
    """Test configuration loading and validation integration."""
    
    def test_config_creation_and_validation(self):
        """Test that configuration is created and validated correctly."""
        config = RedmineConfig(
            url="https://test.redmine.com",
            api_key="test_api_key_1234567890"
        )
        
        # Verify configuration is properly validated
        assert config.url == "https://test.redmine.com"
        assert config.api_key == "test_api_key_1234567890"
        assert config.timeout == 30
        assert config.log_level == "INFO"
    
    def test_config_url_normalization(self):
        """Test that URL normalization works correctly."""
        config = RedmineConfig(
            url="https://test.redmine.com/",  # With trailing slash
            api_key="test_api_key_1234567890"
        )
        
        # Trailing slash should be removed
        assert config.url == "https://test.redmine.com"


class TestClientIntegration:
    """Test Redmine client integration with configuration."""
    
    def test_client_initialization_with_config(self, test_config):
        """Test that client initializes correctly with configuration."""
        client = RedmineClient(test_config)
        
        assert client.config == test_config
        assert client._redmine is None  # Lazy loading
        assert client._connection_validated is False
    
    @patch('redmine_mcp_server.redmine_client.Redmine')
    def test_client_redmine_property_lazy_loading(self, mock_redmine_class, test_config):
        """Test that Redmine connection is created lazily."""
        mock_redmine_instance = Mock()
        mock_redmine_class.return_value = mock_redmine_instance
        
        client = RedmineClient(test_config)
        
        # First access should create the connection
        redmine = client.redmine
        assert redmine == mock_redmine_instance
        
        # Verify correct initialization parameters
        mock_redmine_class.assert_called_once_with(
            "https://test.redmine.com",
            key="test_api_key_1234567890",
            requests={'timeout': 30, 'verify': True}
        )


class TestToolIntegration:
    """Test MCP tool integration with client and models."""
    
    @pytest.mark.asyncio
    async def test_list_issues_tool_integration(self, test_config, mock_redmine_data):
        """Test complete integration of list_issues tool."""
        client = RedmineClient(test_config)
        
        # Mock the client method to return test data
        with patch.object(client, 'get_issues') as mock_get_issues:
            mock_get_issues.return_value = [mock_redmine_data['issue']]
            
            # Call the tool handler
            result = await handle_list_issues(client, {
                'project_id': 1,
                'limit': 10
            })
            
            # Verify the result
            assert len(result) == 1
            assert "Integration Test Issue" in result[0].text
            assert "Test Project" in result[0].text
            assert "Test User" in result[0].text
            
            # Verify the client was called correctly
            mock_get_issues.assert_called_once()
            filter_arg = mock_get_issues.call_args[0][0]
            assert filter_arg.project_id == 1
            assert filter_arg.limit == 10
    
    @pytest.mark.asyncio
    async def test_create_issue_tool_integration(self, test_config, mock_redmine_data):
        """Test complete integration of create_issue tool."""
        client = RedmineClient(test_config)
        
        # Mock the client method to return test data
        with patch.object(client, 'create_issue') as mock_create_issue:
            mock_create_issue.return_value = mock_redmine_data['issue']
            
            # Call the tool handler
            result = await handle_create_issue(client, {
                'project_id': 1,
                'subject': 'New Integration Test Issue',
                'description': 'This is a new test issue'
            })
            
            # Verify the result
            assert len(result) == 1
            assert "Successfully created issue" in result[0].text
            assert "Integration Test Issue" in result[0].text
            
            # Verify the client was called correctly
            mock_create_issue.assert_called_once()
            request_arg = mock_create_issue.call_args[0][0]
            assert request_arg.project_id == 1
            assert request_arg.subject == 'New Integration Test Issue'
            assert request_arg.description == 'This is a new test issue'


class TestErrorHandlingIntegration:
    """Test error handling integration across components."""
    
    @pytest.mark.asyncio
    async def test_tool_error_handling_integration(self, test_config):
        """Test that errors are properly handled across the tool chain."""
        from redmine_mcp_server.redmine_client import RedmineNotFoundError
        
        client = RedmineClient(test_config)
        
        # Mock the client to raise an error
        with patch.object(client, 'get_issues') as mock_get_issues:
            mock_get_issues.side_effect = RedmineNotFoundError("Project not found")
            
            # Call the tool handler
            result = await handle_list_issues(client, {'project_id': 999})
            
            # Verify error is handled gracefully
            assert len(result) == 1
            assert "Error" in result[0].text
            assert "Project not found" in result[0].text
    
    def test_config_validation_error_integration(self):
        """Test that configuration validation errors are properly raised."""
        with pytest.raises(ValueError, match="REDMINE_URL is required"):
            RedmineConfig(
                url="",  # Invalid empty URL
                api_key="test_api_key_1234567890"
            )
        
        with pytest.raises(ValueError, match="REDMINE_API_KEY appears to be too short"):
            RedmineConfig(
                url="https://test.redmine.com",
                api_key="short"  # Too short API key
            )


class TestDataFlowIntegration:
    """Test data flow integration between components."""
    
    def test_model_serialization_integration(self, mock_redmine_data):
        """Test that models serialize correctly for tool responses."""
        issue = mock_redmine_data['issue']
        
        # Test that the model can be converted to dict (for JSON serialization)
        issue_dict = issue.model_dump()
        
        assert issue_dict['id'] == 1
        assert issue_dict['subject'] == "Integration Test Issue"
        assert issue_dict['project']['name'] == "Test Project"
        assert issue_dict['assignee']['login'] == "testuser"
    
    def test_filter_model_integration(self):
        """Test that filter models work correctly with client methods."""
        from redmine_mcp_server.models import IssueFilter
        
        # Create a filter with various parameters
        filter_obj = IssueFilter(
            project_id=1,
            status_id=2,
            assigned_to_id=3,
            limit=25,
            offset=0
        )
        
        # Verify filter properties
        assert filter_obj.project_id == 1
        assert filter_obj.status_id == 2
        assert filter_obj.assigned_to_id == 3
        assert filter_obj.limit == 25
        assert filter_obj.offset == 0


class TestSystemIntegration:
    """Test overall system integration."""
    
    @pytest.mark.asyncio
    async def test_complete_workflow_integration(self, test_config, mock_redmine_data):
        """Test a complete workflow from configuration to tool execution."""
        # 1. Create configuration
        config = test_config
        assert config.url == "https://test.redmine.com"
        
        # 2. Create client with configuration
        client = RedmineClient(config)
        assert client.config == config
        
        # 3. Mock client methods for the workflow
        with patch.object(client, 'get_issues') as mock_get_issues, \
             patch.object(client, 'create_issue') as mock_create_issue:
            
            # Setup mock responses
            mock_get_issues.return_value = [mock_redmine_data['issue']]
            mock_create_issue.return_value = mock_redmine_data['issue']
            
            # 4. Execute list issues tool
            list_result = await handle_list_issues(client, {'limit': 5})
            assert len(list_result) == 1
            assert "Integration Test Issue" in list_result[0].text
            
            # 5. Execute create issue tool
            create_result = await handle_create_issue(client, {
                'project_id': 1,
                'subject': 'Workflow Test Issue',
                'description': 'Testing complete workflow'
            })
            assert len(create_result) == 1
            assert "Successfully created issue" in create_result[0].text
            
            # 6. Verify all components worked together
            assert mock_get_issues.called
            assert mock_create_issue.called
    
    def test_configuration_environment_integration(self):
        """Test configuration loading from environment variables."""
        import os
        from unittest.mock import patch
        from redmine_mcp_server.config import load_config
        
        # Mock environment variables
        env_vars = {
            'REDMINE_URL': 'https://env.redmine.com',
            'REDMINE_API_KEY': 'env_api_key_1234567890',
            'REDMINE_TIMEOUT': '60',
            'LOG_LEVEL': 'DEBUG'
        }
        
        with patch.dict(os.environ, env_vars):
            config = load_config()
            
            assert config.url == "https://env.redmine.com"
            assert config.api_key == "env_api_key_1234567890"
            assert config.timeout == 60
            assert config.log_level == "DEBUG"