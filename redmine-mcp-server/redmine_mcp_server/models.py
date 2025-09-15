"""
Data models for Redmine MCP Server.

This module defines Pydantic models for Redmine data structures
with validation and serialization capabilities.
"""

from datetime import datetime, date
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, validator


class User(BaseModel):
    """Redmine user model."""
    
    id: int = Field(..., description="User ID")
    login: str = Field(..., description="User login name")
    firstname: str = Field(..., description="User first name")
    lastname: str = Field(..., description="User last name")
    mail: str = Field(..., description="User email address")
    
    @validator('mail')
    def validate_email(cls, v):
        """Basic email validation."""
        if '@' not in v:
            raise ValueError('Invalid email address')
        return v
    
    @property
    def full_name(self) -> str:
        """Get user's full name."""
        return f"{self.firstname} {self.lastname}".strip()
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }


class Project(BaseModel):
    """Redmine project model."""
    
    id: int = Field(..., description="Project ID")
    name: str = Field(..., description="Project name")
    identifier: str = Field(..., description="Project identifier")
    description: str = Field(default="", description="Project description")
    status: int = Field(..., description="Project status")
    created_on: datetime = Field(..., description="Project creation date")
    
    @validator('identifier')
    def validate_identifier(cls, v):
        """Validate project identifier format."""
        if not v or not v.replace('-', '').replace('_', '').isalnum():
            raise ValueError('Project identifier must contain only alphanumeric characters, hyphens, and underscores')
        return v
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }


class Issue(BaseModel):
    """Redmine issue (ticket) model."""
    
    id: int = Field(..., description="Issue ID")
    subject: str = Field(..., description="Issue subject")
    description: str = Field(default="", description="Issue description")
    project: Project = Field(..., description="Associated project")
    status: Dict[str, Any] = Field(..., description="Issue status")
    priority: Dict[str, Any] = Field(..., description="Issue priority")
    assignee: Optional[User] = Field(None, description="Assigned user")
    author: Optional[User] = Field(None, description="Issue author")
    created_on: datetime = Field(..., description="Issue creation date")
    updated_on: datetime = Field(..., description="Issue last update date")
    due_date: Optional[date] = Field(None, description="Issue due date")
    estimated_hours: Optional[float] = Field(None, description="Estimated hours")
    spent_hours: Optional[float] = Field(None, description="Spent hours")
    done_ratio: int = Field(default=0, description="Completion percentage")
    custom_fields: List[Dict[str, Any]] = Field(default_factory=list, description="Custom fields")
    
    @validator('subject')
    def validate_subject(cls, v):
        """Validate issue subject."""
        if not v or not v.strip():
            raise ValueError('Issue subject cannot be empty')
        return v.strip()
    
    @validator('done_ratio')
    def validate_done_ratio(cls, v):
        """Validate completion percentage."""
        if v < 0 or v > 100:
            raise ValueError('Done ratio must be between 0 and 100')
        return v
    
    @validator('estimated_hours', 'spent_hours')
    def validate_hours(cls, v):
        """Validate hour values."""
        if v is not None and v < 0:
            raise ValueError('Hours cannot be negative')
        return v
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }


class TimeEntry(BaseModel):
    """Redmine time entry model."""
    
    id: int = Field(..., description="Time entry ID")
    issue: Optional[Issue] = Field(None, description="Associated issue")
    project: Project = Field(..., description="Associated project")
    user: User = Field(..., description="User who logged the time")
    activity: Dict[str, Any] = Field(..., description="Activity type")
    hours: float = Field(..., description="Hours spent")
    comments: str = Field(default="", description="Time entry comments")
    spent_on: date = Field(..., description="Date when time was spent")
    created_on: datetime = Field(..., description="Time entry creation date")
    updated_on: datetime = Field(..., description="Time entry last update date")
    
    @validator('hours')
    def validate_hours(cls, v):
        """Validate hours value."""
        if v <= 0:
            raise ValueError('Hours must be positive')
        if v > 24:
            raise ValueError('Hours cannot exceed 24 per day')
        return v
    
    @validator('spent_on')
    def validate_spent_on(cls, v):
        """Validate spent date."""
        if v > date.today():
            raise ValueError('Cannot log time for future dates')
        return v
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }


class IssueFilter(BaseModel):
    """Filter parameters for issue queries."""
    
    project_id: Optional[int] = Field(None, description="Filter by project ID")
    status_id: Optional[int] = Field(None, description="Filter by status ID")
    assigned_to_id: Optional[int] = Field(None, description="Filter by assignee ID")
    author_id: Optional[int] = Field(None, description="Filter by author ID")
    priority_id: Optional[int] = Field(None, description="Filter by priority ID")
    subject: Optional[str] = Field(None, description="Filter by subject (contains)")
    created_on: Optional[str] = Field(None, description="Filter by creation date")
    updated_on: Optional[str] = Field(None, description="Filter by update date")
    limit: int = Field(default=25, description="Maximum number of results")
    offset: int = Field(default=0, description="Result offset for pagination")
    
    @validator('limit')
    def validate_limit(cls, v):
        """Validate limit parameter."""
        if v <= 0:
            raise ValueError('Limit must be positive')
        if v > 100:
            raise ValueError('Limit cannot exceed 100')
        return v
    
    @validator('offset')
    def validate_offset(cls, v):
        """Validate offset parameter."""
        if v < 0:
            raise ValueError('Offset cannot be negative')
        return v


class TimeEntryFilter(BaseModel):
    """Filter parameters for time entry queries."""
    
    project_id: Optional[int] = Field(None, description="Filter by project ID")
    issue_id: Optional[int] = Field(None, description="Filter by issue ID")
    user_id: Optional[int] = Field(None, description="Filter by user ID")
    activity_id: Optional[int] = Field(None, description="Filter by activity ID")
    spent_on: Optional[str] = Field(None, description="Filter by spent date")
    from_date: Optional[date] = Field(None, description="Filter from date")
    to_date: Optional[date] = Field(None, description="Filter to date")
    limit: int = Field(default=25, description="Maximum number of results")
    offset: int = Field(default=0, description="Result offset for pagination")
    
    @validator('limit')
    def validate_limit(cls, v):
        """Validate limit parameter."""
        if v <= 0:
            raise ValueError('Limit must be positive')
        if v > 100:
            raise ValueError('Limit cannot exceed 100')
        return v
    
    @validator('offset')
    def validate_offset(cls, v):
        """Validate offset parameter."""
        if v < 0:
            raise ValueError('Offset cannot be negative')
        return v
    
    @validator('to_date')
    def validate_date_range(cls, v, values):
        """Validate date range."""
        if v and 'from_date' in values and values['from_date']:
            if v < values['from_date']:
                raise ValueError('to_date must be after from_date')
        return v


class CreateIssueRequest(BaseModel):
    """Request model for creating new issues."""
    
    project_id: int = Field(..., description="Project ID")
    subject: str = Field(..., description="Issue subject")
    description: str = Field(default="", description="Issue description")
    status_id: Optional[int] = Field(None, description="Status ID")
    priority_id: Optional[int] = Field(None, description="Priority ID")
    assigned_to_id: Optional[int] = Field(None, description="Assignee user ID")
    due_date: Optional[date] = Field(None, description="Due date")
    estimated_hours: Optional[float] = Field(None, description="Estimated hours")
    done_ratio: int = Field(default=0, description="Completion percentage")
    custom_fields: List[Dict[str, Any]] = Field(default_factory=list, description="Custom fields")
    
    @validator('subject')
    def validate_subject(cls, v):
        """Validate issue subject."""
        if not v or not v.strip():
            raise ValueError('Issue subject cannot be empty')
        return v.strip()
    
    @validator('done_ratio')
    def validate_done_ratio(cls, v):
        """Validate completion percentage."""
        if v < 0 or v > 100:
            raise ValueError('Done ratio must be between 0 and 100')
        return v
    
    @validator('estimated_hours')
    def validate_estimated_hours(cls, v):
        """Validate estimated hours."""
        if v is not None and v < 0:
            raise ValueError('Estimated hours cannot be negative')
        return v


class UpdateIssueRequest(BaseModel):
    """Request model for updating existing issues."""
    
    subject: Optional[str] = Field(None, description="Issue subject")
    description: Optional[str] = Field(None, description="Issue description")
    status_id: Optional[int] = Field(None, description="Status ID")
    priority_id: Optional[int] = Field(None, description="Priority ID")
    assigned_to_id: Optional[int] = Field(None, description="Assignee user ID")
    due_date: Optional[date] = Field(None, description="Due date")
    estimated_hours: Optional[float] = Field(None, description="Estimated hours")
    done_ratio: Optional[int] = Field(None, description="Completion percentage")
    notes: Optional[str] = Field(None, description="Update notes")
    custom_fields: Optional[List[Dict[str, Any]]] = Field(None, description="Custom fields")
    
    @validator('subject')
    def validate_subject(cls, v):
        """Validate issue subject."""
        if v is not None and (not v or not v.strip()):
            raise ValueError('Issue subject cannot be empty')
        return v.strip() if v else v
    
    @validator('done_ratio')
    def validate_done_ratio(cls, v):
        """Validate completion percentage."""
        if v is not None and (v < 0 or v > 100):
            raise ValueError('Done ratio must be between 0 and 100')
        return v
    
    @validator('estimated_hours')
    def validate_estimated_hours(cls, v):
        """Validate estimated hours."""
        if v is not None and v < 0:
            raise ValueError('Estimated hours cannot be negative')
        return v


class CreateTimeEntryRequest(BaseModel):
    """Request model for creating time entries."""
    
    issue_id: Optional[int] = Field(None, description="Issue ID")
    project_id: Optional[int] = Field(None, description="Project ID")
    hours: float = Field(..., description="Hours spent")
    activity_id: int = Field(..., description="Activity type ID")
    comments: str = Field(default="", description="Time entry comments")
    spent_on: Optional[date] = Field(None, description="Date when time was spent")
    
    @validator('hours')
    def validate_hours(cls, v):
        """Validate hours value."""
        if v <= 0:
            raise ValueError('Hours must be positive')
        if v > 24:
            raise ValueError('Hours cannot exceed 24 per day')
        return v
    
    @validator('spent_on')
    def validate_spent_on(cls, v):
        """Validate spent date."""
        if v and v > date.today():
            raise ValueError('Cannot log time for future dates')
        return v or date.today()
    
    def __init__(self, **data):
        """Initialize with default spent_on if not provided."""
        if 'spent_on' not in data or data['spent_on'] is None:
            data['spent_on'] = date.today()
        super().__init__(**data)
        
        # Validate that either issue_id or project_id is provided
        if not self.issue_id and not self.project_id:
            raise ValueError('Either issue_id or project_id must be provided')