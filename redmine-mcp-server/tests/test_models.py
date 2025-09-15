"""
Unit tests for data models.

Tests the Pydantic models for Redmine data structures including validation
and serialization functionality.
"""

import pytest
from datetime import datetime, date
from pydantic import ValidationError

from redmine_mcp_server.models import (
    User, Project, Issue, TimeEntry, IssueFilter, TimeEntryFilter,
    CreateIssueRequest, UpdateIssueRequest, CreateTimeEntryRequest
)


class TestUser:
    """Test cases for User model."""
    
    def test_valid_user_creation(self):
        """Test creating a valid user."""
        user = User(
            id=1,
            login="testuser",
            firstname="Test",
            lastname="User",
            mail="test@example.com"
        )
        
        assert user.id == 1
        assert user.login == "testuser"
        assert user.firstname == "Test"
        assert user.lastname == "User"
        assert user.mail == "test@example.com"
        assert user.full_name == "Test User"
    
    def test_user_full_name_with_empty_names(self):
        """Test full name property with empty first or last name."""
        user = User(
            id=1,
            login="testuser",
            firstname="",
            lastname="User",
            mail="test@example.com"
        )
        assert user.full_name == "User"
        
        user = User(
            id=1,
            login="testuser",
            firstname="Test",
            lastname="",
            mail="test@example.com"
        )
        assert user.full_name == "Test"
    
    def test_user_email_validation(self):
        """Test email validation."""
        with pytest.raises(ValidationError, match="Invalid email address"):
            User(
                id=1,
                login="testuser",
                firstname="Test",
                lastname="User",
                mail="invalid-email"
            )


class TestProject:
    """Test cases for Project model."""
    
    def test_valid_project_creation(self):
        """Test creating a valid project."""
        created_on = datetime.now()
        project = Project(
            id=1,
            name="Test Project",
            identifier="test-project",
            description="A test project",
            status=1,
            created_on=created_on
        )
        
        assert project.id == 1
        assert project.name == "Test Project"
        assert project.identifier == "test-project"
        assert project.description == "A test project"
        assert project.status == 1
        assert project.created_on == created_on
    
    def test_project_identifier_validation_valid(self):
        """Test project identifier validation with valid identifiers."""
        valid_identifiers = ["test-project", "test_project", "testproject123", "test-123_abc"]
        
        for identifier in valid_identifiers:
            project = Project(
                id=1,
                name="Test Project",
                identifier=identifier,
                status=1,
                created_on=datetime.now()
            )
            assert project.identifier == identifier
    
    def test_project_identifier_validation_invalid(self):
        """Test project identifier validation with invalid identifiers."""
        invalid_identifiers = ["", "test project", "test@project", "test.project"]
        
        for identifier in invalid_identifiers:
            with pytest.raises(ValidationError, match="Project identifier must contain only"):
                Project(
                    id=1,
                    name="Test Project",
                    identifier=identifier,
                    status=1,
                    created_on=datetime.now()
                )


class TestIssue:
    """Test cases for Issue model."""
    
    def create_test_project(self):
        """Helper to create a test project."""
        return Project(
            id=1,
            name="Test Project",
            identifier="test-project",
            status=1,
            created_on=datetime.now()
        )
    
    def create_test_user(self):
        """Helper to create a test user."""
        return User(
            id=1,
            login="testuser",
            firstname="Test",
            lastname="User",
            mail="test@example.com"
        )
    
    def test_valid_issue_creation(self):
        """Test creating a valid issue."""
        project = self.create_test_project()
        user = self.create_test_user()
        created_on = datetime.now()
        updated_on = datetime.now()
        
        issue = Issue(
            id=1,
            subject="Test Issue",
            description="A test issue",
            project=project,
            status={"id": 1, "name": "New"},
            priority={"id": 2, "name": "Normal"},
            assignee=user,
            author=user,
            created_on=created_on,
            updated_on=updated_on,
            due_date=date.today(),
            estimated_hours=8.0,
            spent_hours=2.0,
            done_ratio=25
        )
        
        assert issue.id == 1
        assert issue.subject == "Test Issue"
        assert issue.description == "A test issue"
        assert issue.project == project
        assert issue.assignee == user
        assert issue.done_ratio == 25
    
    def test_issue_subject_validation_empty(self):
        """Test issue subject validation with empty subject."""
        project = self.create_test_project()
        
        with pytest.raises(ValidationError, match="Issue subject cannot be empty"):
            Issue(
                id=1,
                subject="",
                project=project,
                status={"id": 1, "name": "New"},
                priority={"id": 2, "name": "Normal"},
                created_on=datetime.now(),
                updated_on=datetime.now()
            )
    
    def test_issue_done_ratio_validation(self):
        """Test done ratio validation."""
        project = self.create_test_project()
        
        # Test negative value
        with pytest.raises(ValidationError, match="Done ratio must be between 0 and 100"):
            Issue(
                id=1,
                subject="Test Issue",
                project=project,
                status={"id": 1, "name": "New"},
                priority={"id": 2, "name": "Normal"},
                created_on=datetime.now(),
                updated_on=datetime.now(),
                done_ratio=-1
            )
        
        # Test value over 100
        with pytest.raises(ValidationError, match="Done ratio must be between 0 and 100"):
            Issue(
                id=1,
                subject="Test Issue",
                project=project,
                status={"id": 1, "name": "New"},
                priority={"id": 2, "name": "Normal"},
                created_on=datetime.now(),
                updated_on=datetime.now(),
                done_ratio=101
            )
    
    def test_issue_hours_validation(self):
        """Test hours validation for estimated and spent hours."""
        project = self.create_test_project()
        
        # Test negative estimated hours
        with pytest.raises(ValidationError, match="Hours cannot be negative"):
            Issue(
                id=1,
                subject="Test Issue",
                project=project,
                status={"id": 1, "name": "New"},
                priority={"id": 2, "name": "Normal"},
                created_on=datetime.now(),
                updated_on=datetime.now(),
                estimated_hours=-1.0
            )
        
        # Test negative spent hours
        with pytest.raises(ValidationError, match="Hours cannot be negative"):
            Issue(
                id=1,
                subject="Test Issue",
                project=project,
                status={"id": 1, "name": "New"},
                priority={"id": 2, "name": "Normal"},
                created_on=datetime.now(),
                updated_on=datetime.now(),
                spent_hours=-1.0
            )


class TestTimeEntry:
    """Test cases for TimeEntry model."""
    
    def create_test_project(self):
        """Helper to create a test project."""
        return Project(
            id=1,
            name="Test Project",
            identifier="test-project",
            status=1,
            created_on=datetime.now()
        )
    
    def create_test_user(self):
        """Helper to create a test user."""
        return User(
            id=1,
            login="testuser",
            firstname="Test",
            lastname="User",
            mail="test@example.com"
        )
    
    def test_valid_time_entry_creation(self):
        """Test creating a valid time entry."""
        project = self.create_test_project()
        user = self.create_test_user()
        spent_on = date.today()
        created_on = datetime.now()
        updated_on = datetime.now()
        
        time_entry = TimeEntry(
            id=1,
            project=project,
            user=user,
            activity={"id": 1, "name": "Development"},
            hours=8.0,
            comments="Working on feature",
            spent_on=spent_on,
            created_on=created_on,
            updated_on=updated_on
        )
        
        assert time_entry.id == 1
        assert time_entry.project == project
        assert time_entry.user == user
        assert time_entry.hours == 8.0
        assert time_entry.comments == "Working on feature"
        assert time_entry.spent_on == spent_on
    
    def test_time_entry_hours_validation(self):
        """Test hours validation."""
        project = self.create_test_project()
        user = self.create_test_user()
        
        # Test zero hours
        with pytest.raises(ValidationError, match="Hours must be positive"):
            TimeEntry(
                id=1,
                project=project,
                user=user,
                activity={"id": 1, "name": "Development"},
                hours=0.0,
                spent_on=date.today(),
                created_on=datetime.now(),
                updated_on=datetime.now()
            )
        
        # Test negative hours
        with pytest.raises(ValidationError, match="Hours must be positive"):
            TimeEntry(
                id=1,
                project=project,
                user=user,
                activity={"id": 1, "name": "Development"},
                hours=-1.0,
                spent_on=date.today(),
                created_on=datetime.now(),
                updated_on=datetime.now()
            )
        
        # Test hours over 24
        with pytest.raises(ValidationError, match="Hours cannot exceed 24 per day"):
            TimeEntry(
                id=1,
                project=project,
                user=user,
                activity={"id": 1, "name": "Development"},
                hours=25.0,
                spent_on=date.today(),
                created_on=datetime.now(),
                updated_on=datetime.now()
            )
    
    def test_time_entry_spent_on_validation(self):
        """Test spent_on date validation."""
        project = self.create_test_project()
        user = self.create_test_user()
        
        # Test future date
        from datetime import timedelta
        future_date = date.today() + timedelta(days=1)
        
        with pytest.raises(ValidationError, match="Cannot log time for future dates"):
            TimeEntry(
                id=1,
                project=project,
                user=user,
                activity={"id": 1, "name": "Development"},
                hours=8.0,
                spent_on=future_date,
                created_on=datetime.now(),
                updated_on=datetime.now()
            )


class TestFilterModels:
    """Test cases for filter models."""
    
    def test_issue_filter_validation(self):
        """Test IssueFilter validation."""
        # Test valid filter
        filter_obj = IssueFilter(
            project_id=1,
            status_id=1,
            limit=50,
            offset=10
        )
        assert filter_obj.project_id == 1
        assert filter_obj.limit == 50
        assert filter_obj.offset == 10
        
        # Test invalid limit
        with pytest.raises(ValidationError, match="Limit must be positive"):
            IssueFilter(limit=0)
        
        with pytest.raises(ValidationError, match="Limit cannot exceed 100"):
            IssueFilter(limit=101)
        
        # Test invalid offset
        with pytest.raises(ValidationError, match="Offset cannot be negative"):
            IssueFilter(offset=-1)
    
    def test_time_entry_filter_validation(self):
        """Test TimeEntryFilter validation."""
        # Test valid date range
        from_date = date(2023, 1, 1)
        to_date = date(2023, 1, 31)
        
        filter_obj = TimeEntryFilter(
            from_date=from_date,
            to_date=to_date
        )
        assert filter_obj.from_date == from_date
        assert filter_obj.to_date == to_date
        
        # Test invalid date range
        with pytest.raises(ValidationError, match="to_date must be after from_date"):
            TimeEntryFilter(
                from_date=date(2023, 1, 31),
                to_date=date(2023, 1, 1)
            )


class TestRequestModels:
    """Test cases for request models."""
    
    def test_create_issue_request_validation(self):
        """Test CreateIssueRequest validation."""
        # Test valid request
        request = CreateIssueRequest(
            project_id=1,
            subject="Test Issue",
            description="Test description",
            done_ratio=50
        )
        assert request.project_id == 1
        assert request.subject == "Test Issue"
        assert request.done_ratio == 50
        
        # Test empty subject
        with pytest.raises(ValidationError, match="Issue subject cannot be empty"):
            CreateIssueRequest(
                project_id=1,
                subject="",
                description="Test description"
            )
    
    def test_create_time_entry_request_validation(self):
        """Test CreateTimeEntryRequest validation."""
        # Test valid request with issue_id
        request = CreateTimeEntryRequest(
            issue_id=1,
            hours=8.0,
            activity_id=1,
            comments="Working on feature"
        )
        assert request.issue_id == 1
        assert request.hours == 8.0
        assert request.spent_on == date.today()
        
        # Test valid request with project_id
        request = CreateTimeEntryRequest(
            project_id=1,
            hours=4.0,
            activity_id=1
        )
        assert request.project_id == 1
        assert request.hours == 4.0
        
        # Test missing both issue_id and project_id
        with pytest.raises(ValueError, match="Either issue_id or project_id must be provided"):
            CreateTimeEntryRequest(
                hours=8.0,
                activity_id=1
            )
        
        # Test invalid hours
        with pytest.raises(ValidationError, match="Hours must be positive"):
            CreateTimeEntryRequest(
                issue_id=1,
                hours=0.0,
                activity_id=1
            )
        
        # Test future date
        from datetime import timedelta
        future_date = date.today() + timedelta(days=1)
        
        with pytest.raises(ValidationError, match="Cannot log time for future dates"):
            CreateTimeEntryRequest(
                issue_id=1,
                hours=8.0,
                activity_id=1,
                spent_on=future_date
            )