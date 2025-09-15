"""
Unit tests for MCP tools.

Tests the MCP tool implementations for issues, projects, users, and time entries
with mocked Redmine client responses.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, date

from mcp.types import TextContent

from redmine_mcp_server.tools.issues import (
    ListIssuesArgs, GetIssueArgs, CreateIssueArgs, UpdateIssueArgs,
    handle_list_issues, handle_get_issue, handle_create_issue, handle_update_issue
)
from redmine_mcp_server.models import Issue, Project, User, TimeEntry
from redmine_mcp_server.redmine_client import RedmineNotFoundError, RedmineValidationError


@pytest.fixture
def mock_client():
    """Create a mock RedmineClient."""
    return Mock()


@pytest.fixture
def sample_user():
    """Create a sample User object."""
    return User(
        id=1,
        login="testuser",
        firstname="Test",
        lastname="User",
        mail="test@example.com"
    )


@pytest.fixture
def sample_project():
    """Create a sample Project object."""
    return Project(
        id=1,
        name="Test Project",
        identifier="test-project",
        description="A test project",
        status=1,
        created_on=datetime.now()
    )


@pytest.fixture
def sample_issue(sample_project, sample_user):
    """Create a sample Issue object."""
    return Issue(
        id=1,
        subject="Test Issue",
        description="A test issue",
        project=sample_project,
        status={"id": 1, "name": "New"},
        priority={"id": 2, "name": "Normal"},
        assignee=sample_user,
        author=sample_user,
        created_on=datetime.now(),
        updated_on=datetime.now(),
        done_ratio=25
    )


@pytest.fixture
def sample_time_entry(sample_project, sample_user):
    """Create a sample TimeEntry object."""
    return TimeEntry(
        id=1,
        project=sample_project,
        user=sample_user,
        activity={"id": 1, "name": "Development"},
        hours=8.0,
        comments="Working on feature",
        spent_on=date.today(),
        created_on=datetime.now(),
        updated_on=datetime.now()
    )


class TestIssueTools:
    """Test cases for issue-related MCP tools."""
    
    @pytest.mark.asyncio
    async def test_list_issues_tool_success(self, mock_client, sample_issue):
        """Test successful issue listing."""
        mock_client.get_issues.return_value = [sample_issue]
        
        args = ListIssuesArgs(project_id=1, limit=10)
        result = await handle_list_issues(mock_client, args.dict())
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "Test Issue" in result[0].text
        assert "Test Project" in result[0].text
        
        # Verify client was called with correct filter
        mock_client.get_issues.assert_called_once()
        call_args = mock_client.get_issues.call_args[0][0]  # First positional argument (filter)
        assert call_args.project_id == 1
        assert call_args.limit == 10
    
    @pytest.mark.asyncio
    async def test_list_issues_tool_empty_result(self, mock_client):
        """Test issue listing with no results."""
        mock_client.get_issues.return_value = []
        
        args = ListIssuesArgs()
        result = await handle_list_issues(mock_client, args.dict())
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "No issues found" in result[0].text
    
    @pytest.mark.asyncio
    async def test_get_issue_tool_success(self, mock_client, sample_issue):
        """Test successful single issue retrieval."""
        mock_client.get_issue.return_value = sample_issue
        
        args = GetIssueArgs(issue_id=1)
        result = await handle_get_issue(mock_client, args.dict())
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "Test Issue" in result[0].text
        assert "Test Project" in result[0].text
        assert "testuser" in result[0].text
        
        mock_client.get_issue.assert_called_once_with(1)
    
    @pytest.mark.asyncio
    async def test_get_issue_tool_not_found(self, mock_client):
        """Test issue retrieval when issue not found."""
        mock_client.get_issue.side_effect = RedmineNotFoundError("Issue 999 not found")
        
        args = GetIssueArgs(issue_id=999)
        result = await handle_get_issue(mock_client, args.dict())
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "Error" in result[0].text
        assert "Issue 999 not found" in result[0].text
    
    @pytest.mark.asyncio
    async def test_create_issue_tool_success(self, mock_client, sample_issue):
        """Test successful issue creation."""
        mock_client.create_issue.return_value = sample_issue
        
        args = CreateIssueArgs(
            project_id=1,
            subject="New Issue",
            description="A new issue"
        )
        result = await handle_create_issue(mock_client, args.dict())
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "Successfully created issue" in result[0].text
        assert "Test Issue" in result[0].text
        
        # Verify client was called with correct request
        mock_client.create_issue.assert_called_once()
        call_args = mock_client.create_issue.call_args[0][0]  # First positional argument (request)
        assert call_args.project_id == 1
        assert call_args.subject == "New Issue"
        assert call_args.description == "A new issue"
    
    @pytest.mark.asyncio
    async def test_create_issue_tool_validation_error(self, mock_client):
        """Test issue creation with validation error."""
        mock_client.create_issue.side_effect = RedmineValidationError("Invalid project ID")
        
        args = CreateIssueArgs(
            project_id=999,
            subject="New Issue",
            description="A new issue"
        )
        result = await handle_create_issue(mock_client, args.dict())
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "Error" in result[0].text
        assert "Invalid project ID" in result[0].text
    
    @pytest.mark.asyncio
    async def test_update_issue_tool_success(self, mock_client, sample_issue):
        """Test successful issue update."""
        mock_client.update_issue.return_value = sample_issue
        
        args = UpdateIssueArgs(
            issue_id=1,
            subject="Updated Issue",
            notes="Updated the issue"
        )
        result = await handle_update_issue(mock_client, args.dict())
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "Successfully updated issue" in result[0].text
        
        # Verify client was called with correct parameters
        mock_client.update_issue.assert_called_once()
        call_args = mock_client.update_issue.call_args
        assert call_args[0][0] == 1  # issue_id
        update_request = call_args[0][1]  # update request
        assert update_request.subject == "Updated Issue"
        assert update_request.notes == "Updated the issue"





class TestToolArgumentValidation:
    """Test cases for tool argument validation."""
    
    def test_list_issues_args_validation(self):
        """Test ListIssuesArgs validation."""
        # Valid args
        args = ListIssuesArgs(project_id=1, limit=50)
        assert args.project_id == 1
        assert args.limit == 50
        
        # Test default values
        args = ListIssuesArgs()
        assert args.limit == 25
        assert args.offset == 0
    
    def test_create_issue_args_validation(self):
        """Test CreateIssueArgs validation."""
        # Valid args
        args = CreateIssueArgs(
            project_id=1,
            subject="Test Issue",
            description="Test description"
        )
        assert args.project_id == 1
        assert args.subject == "Test Issue"
        assert args.description == "Test description"
    



class TestErrorHandling:
    """Test cases for error handling in tools."""
    
    @pytest.mark.asyncio
    async def test_tool_error_handling_generic_exception(self, mock_client):
        """Test generic exception handling in tools."""
        mock_client.get_issues.side_effect = Exception("Unexpected error")
        
        args = ListIssuesArgs()
        result = await handle_list_issues(mock_client, args.dict())
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "Error" in result[0].text
        assert "Unexpected error" in result[0].text