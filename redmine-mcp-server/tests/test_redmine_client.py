"""
Unit tests for Redmine API client.

Tests the RedmineClient class with mocked Redmine API responses
to ensure proper error handling and data conversion.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, date

from redminelib.exceptions import (
    AuthError, ValidationError, ResourceNotFoundError, 
    ServerError, UnknownError as RedmineConnectionError
)

from redmine_mcp_server.config import RedmineConfig
from redmine_mcp_server.redmine_client import (
    RedmineClient, RedmineClientError, RedmineAuthenticationError,
    RedmineConnectionError as ClientConnectionError, RedmineValidationError,
    RedmineNotFoundError
)
from redmine_mcp_server.models import (
    IssueFilter, CreateIssueRequest, UpdateIssueRequest,
    TimeEntryFilter, CreateTimeEntryRequest
)


@pytest.fixture
def config():
    """Create a test configuration."""
    return RedmineConfig(
        url="https://test.redmine.com",
        api_key="test_api_key_1234567890",
        timeout=30
    )


@pytest.fixture
def client(config):
    """Create a RedmineClient instance."""
    return RedmineClient(config)


@pytest.fixture
def mock_redmine():
    """Create a mock Redmine instance."""
    return Mock()


class TestRedmineClientInitialization:
    """Test cases for RedmineClient initialization."""
    
    def test_client_initialization(self, config):
        """Test client initialization with config."""
        client = RedmineClient(config)
        assert client.config == config
        assert client._redmine is None
        assert client._connection_validated is False
    
    def test_redmine_property_lazy_loading(self, client):
        """Test that redmine property creates connection lazily."""
        with patch('redmine_mcp_server.redmine_client.Redmine') as mock_redmine_class:
            mock_redmine_instance = Mock()
            mock_redmine_class.return_value = mock_redmine_instance
            
            # First access should create the connection
            redmine = client.redmine
            assert redmine == mock_redmine_instance
            
            # Verify Redmine was initialized with correct parameters
            mock_redmine_class.assert_called_once_with(
                "https://test.redmine.com",
                key="test_api_key_1234567890",
                requests={'timeout': 30, 'verify': True}
            )
            
            # Second access should return the same instance
            redmine2 = client.redmine
            assert redmine2 == mock_redmine_instance
            assert mock_redmine_class.call_count == 1  # Still only called once


class TestConnectionValidation:
    """Test cases for connection validation."""
    
    def test_validate_connection_success(self, client):
        """Test successful connection validation."""
        mock_user = Mock()
        mock_user.login = "testuser"
        
        with patch.object(client, 'redmine') as mock_redmine:
            mock_redmine.auth.return_value = mock_user
            
            result = client.validate_connection()
            assert result is True
            assert client._connection_validated is True
            mock_redmine.auth.assert_called_once()
    
    def test_validate_connection_auth_error(self, client):
        """Test connection validation with authentication error."""
        with patch.object(client, 'redmine') as mock_redmine:
            mock_redmine.auth.side_effect = AuthError("Invalid API key")
            
            with pytest.raises(RedmineAuthenticationError, match="Invalid API key"):
                client.validate_connection()
            
            assert client._connection_validated is False
    
    def test_validate_connection_server_error(self, client):
        """Test connection validation with server error."""
        with patch.object(client, 'redmine') as mock_redmine:
            mock_redmine.auth.side_effect = ServerError("Server unavailable")
            
            with pytest.raises(ClientConnectionError, match="Failed to connect"):
                client.validate_connection()
            
            assert client._connection_validated is False
    
    def test_ensure_connection_validates_when_needed(self, client):
        """Test that _ensure_connection validates when not already validated."""
        with patch.object(client, 'validate_connection') as mock_validate:
            mock_validate.return_value = True
            
            client._ensure_connection()
            mock_validate.assert_called_once()
            
            # Second call should not validate again
            client._ensure_connection()
            assert mock_validate.call_count == 1


class TestDataConversion:
    """Test cases for data conversion methods."""
    
    def test_convert_redmine_user(self, client):
        """Test converting Redmine user to our User model."""
        mock_redmine_user = Mock()
        mock_redmine_user.id = 1
        mock_redmine_user.login = "testuser"
        mock_redmine_user.firstname = "Test"
        mock_redmine_user.lastname = "User"
        mock_redmine_user.mail = "test@example.com"
        
        user = client._convert_redmine_user(mock_redmine_user)
        
        assert user.id == 1
        assert user.login == "testuser"
        assert user.firstname == "Test"
        assert user.lastname == "User"
        assert user.mail == "test@example.com"
    
    def test_convert_redmine_project(self, client):
        """Test converting Redmine project to our Project model."""
        mock_redmine_project = Mock()
        mock_redmine_project.id = 1
        mock_redmine_project.name = "Test Project"
        mock_redmine_project.identifier = "test-project"
        mock_redmine_project.description = "A test project"
        mock_redmine_project.status = 1
        mock_redmine_project.created_on = datetime(2023, 1, 1, 12, 0, 0)
        
        project = client._convert_redmine_project(mock_redmine_project)
        
        assert project.id == 1
        assert project.name == "Test Project"
        assert project.identifier == "test-project"
        assert project.description == "A test project"
        assert project.status == 1
        assert project.created_on == datetime(2023, 1, 1, 12, 0, 0)
    
    def test_convert_redmine_issue(self, client):
        """Test converting Redmine issue to our Issue model."""
        # Create mock project
        mock_project = Mock()
        mock_project.id = 1
        mock_project.name = "Test Project"
        mock_project.identifier = "test-project"
        mock_project.description = "A test project"
        mock_project.status = 1
        mock_project.created_on = datetime(2023, 1, 1, 12, 0, 0)
        
        # Create mock user
        mock_user = Mock()
        mock_user.id = 1
        mock_user.login = "testuser"
        mock_user.firstname = "Test"
        mock_user.lastname = "User"
        mock_user.mail = "test@example.com"
        
        # Create mock status and priority
        mock_status = Mock()
        mock_status.id = 1
        mock_status.name = "New"
        
        mock_priority = Mock()
        mock_priority.id = 2
        mock_priority.name = "Normal"
        
        # Create mock issue
        mock_redmine_issue = Mock()
        mock_redmine_issue.id = 1
        mock_redmine_issue.subject = "Test Issue"
        mock_redmine_issue.description = "A test issue"
        mock_redmine_issue.project = mock_project
        mock_redmine_issue.status = mock_status
        mock_redmine_issue.priority = mock_priority
        mock_redmine_issue.assigned_to = mock_user
        mock_redmine_issue.author = mock_user
        mock_redmine_issue.created_on = datetime(2023, 1, 1, 12, 0, 0)
        mock_redmine_issue.updated_on = datetime(2023, 1, 2, 12, 0, 0)
        mock_redmine_issue.due_date = date(2023, 1, 15)
        mock_redmine_issue.estimated_hours = 8.0
        mock_redmine_issue.spent_hours = 2.0
        mock_redmine_issue.done_ratio = 25
        mock_redmine_issue.custom_fields = []
        
        issue = client._convert_redmine_issue(mock_redmine_issue)
        
        assert issue.id == 1
        assert issue.subject == "Test Issue"
        assert issue.description == "A test issue"
        assert issue.project.id == 1
        assert issue.status == {"id": 1, "name": "New"}
        assert issue.priority == {"id": 2, "name": "Normal"}
        assert issue.assignee.id == 1
        assert issue.author.id == 1
        assert issue.done_ratio == 25


class TestIssueOperations:
    """Test cases for issue operations."""
    
    def test_get_issues_success(self, client):
        """Test successful issue retrieval."""
        # Mock issue data
        mock_issue = Mock()
        mock_issue.id = 1
        mock_issue.subject = "Test Issue"
        mock_issue.description = "A test issue"
        
        # Mock project
        mock_project = Mock()
        mock_project.id = 1
        mock_project.name = "Test Project"
        mock_project.identifier = "test-project"
        mock_project.description = ""
        mock_project.status = 1
        mock_project.created_on = datetime.now()
        
        # Mock status and priority
        mock_status = Mock()
        mock_status.id = 1
        mock_status.name = "New"
        
        mock_priority = Mock()
        mock_priority.id = 2
        mock_priority.name = "Normal"
        
        mock_issue.project = mock_project
        mock_issue.status = mock_status
        mock_issue.priority = mock_priority
        mock_issue.created_on = datetime.now()
        mock_issue.updated_on = datetime.now()
        mock_issue.custom_fields = []
        
        with patch.object(client, '_ensure_connection'), \
             patch.object(client, 'redmine') as mock_redmine:
            
            mock_redmine.issue.filter.return_value = [mock_issue]
            
            issues = client.get_issues()
            
            assert len(issues) == 1
            assert issues[0].id == 1
            assert issues[0].subject == "Test Issue"
            
            mock_redmine.issue.filter.assert_called_once_with(limit=25, offset=0)
    
    def test_get_issues_with_filters(self, client):
        """Test issue retrieval with filters."""
        filters = IssueFilter(
            project_id=1,
            status_id=2,
            limit=10,
            offset=5
        )
        
        with patch.object(client, '_ensure_connection'), \
             patch.object(client, 'redmine') as mock_redmine:
            
            mock_redmine.issue.filter.return_value = []
            
            client.get_issues(filters)
            
            expected_params = {
                'project_id': 1,
                'status_id': 2,
                'limit': 10,
                'offset': 5
            }
            mock_redmine.issue.filter.assert_called_once_with(**expected_params)
    
    def test_get_issue_success(self, client):
        """Test successful single issue retrieval."""
        mock_issue = Mock()
        mock_issue.id = 1
        mock_issue.subject = "Test Issue"
        
        with patch.object(client, '_ensure_connection'), \
             patch.object(client, 'redmine') as mock_redmine, \
             patch.object(client, '_convert_redmine_issue') as mock_convert:
            
            mock_redmine.issue.get.return_value = mock_issue
            mock_convert.return_value = Mock(id=1, subject="Test Issue")
            
            issue = client.get_issue(1)
            
            assert issue.id == 1
            assert issue.subject == "Test Issue"
            
            mock_redmine.issue.get.assert_called_once_with(
                1, include=['attachments', 'relations', 'changesets', 'journals', 'watchers']
            )
    
    def test_get_issue_not_found(self, client):
        """Test issue retrieval when issue not found."""
        with patch.object(client, '_ensure_connection'), \
             patch.object(client, 'redmine') as mock_redmine:
            
            mock_redmine.issue.get.side_effect = ResourceNotFoundError("Issue not found")
            
            with pytest.raises(RedmineNotFoundError, match="Issue 1 not found"):
                client.get_issue(1)
    
    def test_create_issue_success(self, client):
        """Test successful issue creation."""
        request = CreateIssueRequest(
            project_id=1,
            subject="New Issue",
            description="A new issue"
        )
        
        mock_created_issue = Mock()
        mock_created_issue.id = 1
        
        with patch.object(client, '_ensure_connection'), \
             patch.object(client, 'redmine') as mock_redmine, \
             patch.object(client, 'get_issue') as mock_get_issue:
            
            mock_redmine.issue.create.return_value = mock_created_issue
            mock_get_issue.return_value = Mock(id=1, subject="New Issue")
            
            issue = client.create_issue(request)
            
            assert issue.id == 1
            assert issue.subject == "New Issue"
            
            expected_data = {
                'project_id': 1,
                'subject': 'New Issue',
                'description': 'A new issue',
                'done_ratio': 0
            }
            mock_redmine.issue.create.assert_called_once_with(**expected_data)
            mock_get_issue.assert_called_once_with(1)
    
    def test_create_issue_validation_error(self, client):
        """Test issue creation with validation error."""
        request = CreateIssueRequest(
            project_id=1,
            subject="New Issue",
            description="A new issue"
        )
        
        with patch.object(client, '_ensure_connection'), \
             patch.object(client, 'redmine') as mock_redmine:
            
            mock_redmine.issue.create.side_effect = ValidationError("Invalid data")
            
            with pytest.raises(RedmineValidationError, match="Issue validation failed"):
                client.create_issue(request)


class TestProjectOperations:
    """Test cases for project operations."""
    
    def test_get_projects_success(self, client):
        """Test successful project retrieval."""
        mock_project = Mock()
        mock_project.id = 1
        mock_project.name = "Test Project"
        mock_project.identifier = "test-project"
        mock_project.description = "A test project"
        mock_project.status = 1
        mock_project.created_on = datetime.now()
        
        with patch.object(client, '_ensure_connection'), \
             patch.object(client, 'redmine') as mock_redmine:
            
            mock_redmine.project.filter.return_value = [mock_project]
            
            projects = client.get_projects()
            
            assert len(projects) == 1
            assert projects[0].id == 1
            assert projects[0].name == "Test Project"
            
            mock_redmine.project.filter.assert_called_once_with(limit=25, offset=0)
    
    def test_get_projects_invalid_limit(self, client):
        """Test project retrieval with invalid limit."""
        with patch.object(client, '_ensure_connection'):
            with pytest.raises(RedmineValidationError, match="Limit must be between 1 and 100"):
                client.get_projects(limit=0)
            
            with pytest.raises(RedmineValidationError, match="Limit must be between 1 and 100"):
                client.get_projects(limit=101)
    
    def test_get_project_success(self, client):
        """Test successful single project retrieval."""
        mock_project = Mock()
        mock_project.id = 1
        mock_project.name = "Test Project"
        mock_project.identifier = "test-project"
        mock_project.description = "A test project"
        mock_project.status = 1
        mock_project.created_on = datetime.now()
        
        with patch.object(client, '_ensure_connection'), \
             patch.object(client, 'redmine') as mock_redmine:
            
            mock_redmine.project.get.return_value = mock_project
            
            project = client.get_project(1)
            
            assert project.id == 1
            assert project.name == "Test Project"
            
            mock_redmine.project.get.assert_called_once_with(1)


class TestUserOperations:
    """Test cases for user operations."""
    
    def test_search_users_success(self, client):
        """Test successful user search."""
        mock_user = Mock()
        mock_user.id = 1
        mock_user.login = "testuser"
        mock_user.firstname = "Test"
        mock_user.lastname = "User"
        mock_user.mail = "test@example.com"
        
        with patch.object(client, '_ensure_connection'), \
             patch.object(client, 'redmine') as mock_redmine:
            
            mock_redmine.user.filter.return_value = [mock_user]
            
            users = client.search_users("test")
            
            assert len(users) == 1
            assert users[0].id == 1
            assert users[0].login == "testuser"
            
            mock_redmine.user.filter.assert_called_once_with(name="test", limit=25, offset=0)
    
    def test_search_users_empty_query(self, client):
        """Test user search with empty query."""
        with patch.object(client, '_ensure_connection'):
            with pytest.raises(RedmineValidationError, match="Search query cannot be empty"):
                client.search_users("")


class TestTimeEntryOperations:
    """Test cases for time entry operations."""
    
    def test_create_time_entry_success(self, client):
        """Test successful time entry creation."""
        request = CreateTimeEntryRequest(
            issue_id=1,
            hours=8.0,
            activity_id=1,
            comments="Working on feature"
        )
        
        mock_created_time_entry = Mock()
        mock_created_time_entry.id = 1
        
        with patch.object(client, '_ensure_connection'), \
             patch.object(client, 'redmine') as mock_redmine, \
             patch.object(client, 'get_time_entry') as mock_get_time_entry:
            
            mock_redmine.time_entry.create.return_value = mock_created_time_entry
            mock_get_time_entry.return_value = Mock(id=1, hours=8.0)
            
            time_entry = client.create_time_entry(request)
            
            assert time_entry.id == 1
            assert time_entry.hours == 8.0
            
            expected_data = {
                'issue_id': 1,
                'hours': 8.0,
                'activity_id': 1,
                'comments': 'Working on feature',
                'spent_on': date.today().isoformat()
            }
            mock_redmine.time_entry.create.assert_called_once_with(**expected_data)
    
    def test_get_time_entries_with_filters(self, client):
        """Test time entry retrieval with filters."""
        filters = TimeEntryFilter(
            project_id=1,
            user_id=2,
            limit=10
        )
        
        with patch.object(client, '_ensure_connection'), \
             patch.object(client, 'redmine') as mock_redmine:
            
            mock_redmine.time_entry.filter.return_value = []
            
            client.get_time_entries(filters)
            
            expected_params = {
                'project_id': 1,
                'user_id': 2,
                'limit': 10,
                'offset': 0
            }
            mock_redmine.time_entry.filter.assert_called_once_with(**expected_params)


class TestErrorHandling:
    """Test cases for error handling."""
    
    def test_handle_redmine_error_auth_error(self, client):
        """Test handling of authentication errors."""
        auth_error = AuthError("Invalid API key")
        
        with pytest.raises(RedmineAuthenticationError, match="Authentication failed"):
            client._handle_redmine_error(auth_error, "test operation")
    
    def test_handle_redmine_error_validation_error(self, client):
        """Test handling of validation errors."""
        validation_error = ValidationError("Invalid data")
        
        with pytest.raises(RedmineValidationError, match="Validation error"):
            client._handle_redmine_error(validation_error, "test operation")
    
    def test_handle_redmine_error_not_found_error(self, client):
        """Test handling of not found errors."""
        not_found_error = ResourceNotFoundError("Resource not found")
        
        with pytest.raises(RedmineNotFoundError, match="Resource not found"):
            client._handle_redmine_error(not_found_error, "test operation")
    
    def test_handle_redmine_error_connection_error(self, client):
        """Test handling of connection errors."""
        connection_error = RedmineConnectionError("Connection failed")
        
        with pytest.raises(ClientConnectionError, match="Connection error"):
            client._handle_redmine_error(connection_error, "test operation")
    
    def test_handle_redmine_error_generic_error(self, client):
        """Test handling of generic errors."""
        generic_error = Exception("Unexpected error")
        
        with pytest.raises(RedmineClientError, match="Unexpected error"):
            client._handle_redmine_error(generic_error, "test operation")