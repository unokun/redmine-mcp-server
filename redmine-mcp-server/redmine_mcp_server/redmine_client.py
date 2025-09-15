"""
Redmine API client for MCP Server.

This module provides a client class for interacting with Redmine REST API
using the python-redmine library with proper error handling and data conversion.
"""

import logging
from typing import List, Optional, Dict, Any, Union
from datetime import date, datetime

from redminelib import Redmine
from redminelib.exceptions import (
    BaseRedmineError as RedmineError,
    AuthError,
    ValidationError,
    ResourceNotFoundError,
    ServerError,
    UnknownError as RedmineConnectionError
)

from .config import RedmineConfig
from .models import (
    Issue, Project, User, TimeEntry,
    IssueFilter, TimeEntryFilter,
    CreateIssueRequest, UpdateIssueRequest, CreateTimeEntryRequest
)


logger = logging.getLogger(__name__)


class RedmineClientError(Exception):
    """Base exception for Redmine client errors."""
    pass


class RedmineAuthenticationError(RedmineClientError):
    """Authentication error with Redmine server."""
    pass


class RedmineConnectionError(RedmineClientError):
    """Connection error with Redmine server."""
    pass


class RedmineValidationError(RedmineClientError):
    """Validation error for Redmine operations."""
    pass


class RedmineNotFoundError(RedmineClientError):
    """Resource not found error."""
    pass


class RedmineClient:
    """
    Client for interacting with Redmine REST API.
    
    This class provides methods for managing issues, projects, users,
    and time entries with proper error handling and data conversion.
    """
    
    def __init__(self, config: RedmineConfig):
        """
        Initialize Redmine client.
        
        Args:
            config: Redmine configuration object
        """
        self.config = config
        self._redmine = None
        self._connection_validated = False
        
    @property
    def redmine(self) -> Redmine:
        """Get or create Redmine connection."""
        if self._redmine is None:
            self._redmine = Redmine(
                self.config.url,
                key=self.config.api_key,
                requests={
                    'timeout': self.config.timeout,
                    'verify': True  # Always verify SSL certificates
                }
            )
        return self._redmine
    
    def validate_connection(self) -> bool:
        """
        Validate connection to Redmine server.
        
        Returns:
            bool: True if connection is valid
            
        Raises:
            RedmineAuthenticationError: If authentication fails
            RedmineConnectionError: If connection fails
        """
        try:
            # Try to get current user to validate connection and API key
            user = self.redmine.auth()
            logger.info(f"Successfully connected to Redmine as user: {user.login}")
            self._connection_validated = True
            return True
            
        except AuthError as e:
            logger.error(f"Authentication failed: {e}")
            raise RedmineAuthenticationError(f"Invalid API key or insufficient permissions: {e}")
            
        except (RedmineConnectionError, ServerError) as e:
            logger.error(f"Connection failed: {e}")
            raise RedmineConnectionError(f"Failed to connect to Redmine server: {e}")
            
        except RedmineError as e:
            logger.error(f"Redmine error during connection validation: {e}")
            raise RedmineClientError(f"Redmine error: {e}")
    
    def _ensure_connection(self):
        """Ensure connection is validated before operations."""
        if not self._connection_validated:
            self.validate_connection()
    
    def _convert_redmine_user(self, redmine_user) -> User:
        """Convert Redmine user object to our User model."""
        return User(
            id=redmine_user.id,
            login=redmine_user.login,
            firstname=getattr(redmine_user, 'firstname', ''),
            lastname=getattr(redmine_user, 'lastname', ''),
            mail=getattr(redmine_user, 'mail', '')
        )
    
    def _convert_redmine_project(self, redmine_project) -> Project:
        """Convert Redmine project object to our Project model."""
        return Project(
            id=redmine_project.id,
            name=redmine_project.name,
            identifier=redmine_project.identifier,
            description=getattr(redmine_project, 'description', ''),
            status=getattr(redmine_project, 'status', 1),
            created_on=getattr(redmine_project, 'created_on', datetime.now())
        )
    
    def _convert_redmine_issue(self, redmine_issue) -> Issue:
        """Convert Redmine issue object to our Issue model."""
        # Convert project
        project = self._convert_redmine_project(redmine_issue.project)
        
        # Convert assignee if present
        assignee = None
        if hasattr(redmine_issue, 'assigned_to') and redmine_issue.assigned_to:
            assignee = self._convert_redmine_user(redmine_issue.assigned_to)
        
        # Convert author if present
        author = None
        if hasattr(redmine_issue, 'author') and redmine_issue.author:
            author = self._convert_redmine_user(redmine_issue.author)
        
        # Convert status and priority to dict format
        status = {
            'id': redmine_issue.status.id,
            'name': redmine_issue.status.name
        }
        
        priority = {
            'id': redmine_issue.priority.id,
            'name': redmine_issue.priority.name
        }
        
        # Handle custom fields
        custom_fields = []
        if hasattr(redmine_issue, 'custom_fields'):
            for field in redmine_issue.custom_fields:
                custom_fields.append({
                    'id': field.id,
                    'name': field.name,
                    'value': getattr(field, 'value', '')
                })
        
        return Issue(
            id=redmine_issue.id,
            subject=redmine_issue.subject,
            description=getattr(redmine_issue, 'description', ''),
            project=project,
            status=status,
            priority=priority,
            assignee=assignee,
            author=author,
            created_on=redmine_issue.created_on,
            updated_on=redmine_issue.updated_on,
            due_date=getattr(redmine_issue, 'due_date', None),
            estimated_hours=getattr(redmine_issue, 'estimated_hours', None),
            spent_hours=getattr(redmine_issue, 'spent_hours', None),
            done_ratio=getattr(redmine_issue, 'done_ratio', 0),
            custom_fields=custom_fields
        )
    
    def _convert_redmine_time_entry(self, redmine_time_entry) -> TimeEntry:
        """Convert Redmine time entry object to our TimeEntry model."""
        # Convert associated issue if present
        issue = None
        if hasattr(redmine_time_entry, 'issue') and redmine_time_entry.issue:
            issue = self._convert_redmine_issue(redmine_time_entry.issue)
        
        # Convert project and user
        project = self._convert_redmine_project(redmine_time_entry.project)
        user = self._convert_redmine_user(redmine_time_entry.user)
        
        # Convert activity to dict format
        activity = {
            'id': redmine_time_entry.activity.id,
            'name': redmine_time_entry.activity.name
        }
        
        return TimeEntry(
            id=redmine_time_entry.id,
            issue=issue,
            project=project,
            user=user,
            activity=activity,
            hours=redmine_time_entry.hours,
            comments=getattr(redmine_time_entry, 'comments', ''),
            spent_on=redmine_time_entry.spent_on,
            created_on=redmine_time_entry.created_on,
            updated_on=redmine_time_entry.updated_on
        )
    
    def _handle_redmine_error(self, error: Exception, operation: str):
        """Handle and convert Redmine errors to appropriate client errors."""
        if isinstance(error, AuthError):
            raise RedmineAuthenticationError(f"Authentication failed during {operation}: {error}")
        elif isinstance(error, ValidationError):
            raise RedmineValidationError(f"Validation error during {operation}: {error}")
        elif isinstance(error, ResourceNotFoundError):
            raise RedmineNotFoundError(f"Resource not found during {operation}: {error}")
        elif isinstance(error, (RedmineConnectionError, ServerError)):
            raise RedmineConnectionError(f"Connection error during {operation}: {error}")
        elif isinstance(error, RedmineError):
            raise RedmineClientError(f"Redmine error during {operation}: {error}")
        else:
            raise RedmineClientError(f"Unexpected error during {operation}: {error}") 
   
    def test_connection(self) -> Dict[str, Any]:
        """
        Test connection to Redmine server and return server information.
        
        Returns:
            Dict containing connection test results and server info
            
        Raises:
            RedmineAuthenticationError: If authentication fails
            RedmineConnectionError: If connection fails
        """
        try:
            self._ensure_connection()
            
            # Get current user info
            current_user = self.redmine.auth()
            
            # Try to get some basic server info
            try:
                projects_count = len(list(self.redmine.project.all()[:1]))  # Just check if we can access projects
            except Exception:
                projects_count = None
            
            return {
                'status': 'success',
                'server_url': self.config.url,
                'current_user': {
                    'id': current_user.id,
                    'login': current_user.login,
                    'name': f"{getattr(current_user, 'firstname', '')} {getattr(current_user, 'lastname', '')}".strip()
                },
                'can_access_projects': projects_count is not None,
                'connection_validated': True
            }
            
        except (RedmineAuthenticationError, RedmineConnectionError) as e:
            logger.error(f"Connection test failed: {e}")
            return {
                'status': 'failed',
                'server_url': self.config.url,
                'error': str(e),
                'connection_validated': False
            }
    
    def get_server_info(self) -> Dict[str, Any]:
        """
        Get basic server information.
        
        Returns:
            Dict containing server information
        """
        self._ensure_connection()
        
        try:
            # Get current user
            current_user = self.redmine.auth()
            
            return {
                'server_url': self.config.url,
                'api_version': 'REST API',  # Redmine doesn't expose version via API
                'current_user': self._convert_redmine_user(current_user).dict(),
                'timeout': self.config.timeout
            }
            
        except RedmineError as e:
            self._handle_redmine_error(e, "getting server info")    
 
   # Issue (Ticket) Operations
    
    def get_issues(self, filters: Optional[IssueFilter] = None) -> List[Issue]:
        """
        Get list of issues with optional filtering.
        
        Args:
            filters: Optional filter parameters
            
        Returns:
            List of Issue objects
            
        Raises:
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            # Build filter parameters
            params = {}
            if filters:
                if filters.project_id:
                    params['project_id'] = filters.project_id
                if filters.status_id:
                    params['status_id'] = filters.status_id
                if filters.assigned_to_id:
                    params['assigned_to_id'] = filters.assigned_to_id
                if filters.author_id:
                    params['author_id'] = filters.author_id
                if filters.priority_id:
                    params['priority_id'] = filters.priority_id
                if filters.subject:
                    params['subject'] = f"~{filters.subject}"  # Contains search
                if filters.created_on:
                    params['created_on'] = filters.created_on
                if filters.updated_on:
                    params['updated_on'] = filters.updated_on
                
                params['limit'] = filters.limit
                params['offset'] = filters.offset
            else:
                params['limit'] = 25
                params['offset'] = 0
            
            # Get issues from Redmine
            redmine_issues = self.redmine.issue.filter(**params)
            
            # Convert to our Issue models
            issues = []
            for redmine_issue in redmine_issues:
                try:
                    issue = self._convert_redmine_issue(redmine_issue)
                    issues.append(issue)
                except Exception as e:
                    logger.warning(f"Failed to convert issue {redmine_issue.id}: {e}")
                    continue
            
            logger.info(f"Retrieved {len(issues)} issues")
            return issues
            
        except RedmineError as e:
            self._handle_redmine_error(e, "getting issues")
    
    def get_issue(self, issue_id: int) -> Issue:
        """
        Get specific issue by ID.
        
        Args:
            issue_id: Issue ID to retrieve
            
        Returns:
            Issue object
            
        Raises:
            RedmineNotFoundError: If issue not found
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            # Get issue with all details
            redmine_issue = self.redmine.issue.get(
                issue_id,
                include=['attachments', 'relations', 'changesets', 'journals', 'watchers']
            )
            
            issue = self._convert_redmine_issue(redmine_issue)
            logger.info(f"Retrieved issue {issue_id}: {issue.subject}")
            return issue
            
        except ResourceNotFoundError:
            raise RedmineNotFoundError(f"Issue {issue_id} not found")
        except RedmineError as e:
            self._handle_redmine_error(e, f"getting issue {issue_id}")
    
    def create_issue(self, request: CreateIssueRequest) -> Issue:
        """
        Create new issue.
        
        Args:
            request: Issue creation request
            
        Returns:
            Created Issue object
            
        Raises:
            RedmineValidationError: If validation fails
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            # Prepare issue data
            issue_data = {
                'project_id': request.project_id,
                'subject': request.subject,
                'description': request.description,
                'done_ratio': request.done_ratio
            }
            
            # Add optional fields
            if request.status_id:
                issue_data['status_id'] = request.status_id
            if request.priority_id:
                issue_data['priority_id'] = request.priority_id
            if request.assigned_to_id:
                issue_data['assigned_to_id'] = request.assigned_to_id
            if request.due_date:
                issue_data['due_date'] = request.due_date.isoformat()
            if request.estimated_hours:
                issue_data['estimated_hours'] = request.estimated_hours
            if request.custom_fields:
                issue_data['custom_fields'] = request.custom_fields
            
            # Create issue
            redmine_issue = self.redmine.issue.create(**issue_data)
            
            # Get the created issue with full details
            created_issue = self.get_issue(redmine_issue.id)
            logger.info(f"Created issue {created_issue.id}: {created_issue.subject}")
            return created_issue
            
        except ValidationError as e:
            raise RedmineValidationError(f"Issue validation failed: {e}")
        except RedmineError as e:
            self._handle_redmine_error(e, "creating issue")
    
    def update_issue(self, issue_id: int, request: UpdateIssueRequest) -> Issue:
        """
        Update existing issue.
        
        Args:
            issue_id: Issue ID to update
            request: Issue update request
            
        Returns:
            Updated Issue object
            
        Raises:
            RedmineNotFoundError: If issue not found
            RedmineValidationError: If validation fails
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            # Prepare update data (only include fields that are set)
            update_data = {}
            
            if request.subject is not None:
                update_data['subject'] = request.subject
            if request.description is not None:
                update_data['description'] = request.description
            if request.status_id is not None:
                update_data['status_id'] = request.status_id
            if request.priority_id is not None:
                update_data['priority_id'] = request.priority_id
            if request.assigned_to_id is not None:
                update_data['assigned_to_id'] = request.assigned_to_id
            if request.due_date is not None:
                update_data['due_date'] = request.due_date.isoformat()
            if request.estimated_hours is not None:
                update_data['estimated_hours'] = request.estimated_hours
            if request.done_ratio is not None:
                update_data['done_ratio'] = request.done_ratio
            if request.notes is not None:
                update_data['notes'] = request.notes
            if request.custom_fields is not None:
                update_data['custom_fields'] = request.custom_fields
            
            # Update issue
            self.redmine.issue.update(issue_id, **update_data)
            
            # Get the updated issue with full details
            updated_issue = self.get_issue(issue_id)
            logger.info(f"Updated issue {issue_id}: {updated_issue.subject}")
            return updated_issue
            
        except ResourceNotFoundError:
            raise RedmineNotFoundError(f"Issue {issue_id} not found")
        except ValidationError as e:
            raise RedmineValidationError(f"Issue update validation failed: {e}")
        except RedmineError as e:
            self._handle_redmine_error(e, f"updating issue {issue_id}") 
   
    # Project Operations
    
    def get_projects(self, limit: int = 25, offset: int = 0) -> List[Project]:
        """
        Get list of projects with pagination.
        
        Args:
            limit: Maximum number of projects to return
            offset: Number of projects to skip
            
        Returns:
            List of Project objects
            
        Raises:
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            # Validate pagination parameters
            if limit <= 0 or limit > 100:
                raise RedmineValidationError("Limit must be between 1 and 100")
            if offset < 0:
                raise RedmineValidationError("Offset cannot be negative")
            
            # Get projects from Redmine
            redmine_projects = self.redmine.project.filter(limit=limit, offset=offset)
            
            # Convert to our Project models
            projects = []
            for redmine_project in redmine_projects:
                try:
                    project = self._convert_redmine_project(redmine_project)
                    projects.append(project)
                except Exception as e:
                    logger.warning(f"Failed to convert project {redmine_project.id}: {e}")
                    continue
            
            logger.info(f"Retrieved {len(projects)} projects")
            return projects
            
        except RedmineError as e:
            self._handle_redmine_error(e, "getting projects")
    
    def get_project(self, project_id: Union[int, str]) -> Project:
        """
        Get specific project by ID or identifier.
        
        Args:
            project_id: Project ID (int) or identifier (str)
            
        Returns:
            Project object
            
        Raises:
            RedmineNotFoundError: If project not found
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            redmine_project = self.redmine.project.get(project_id)
            project = self._convert_redmine_project(redmine_project)
            logger.info(f"Retrieved project {project_id}: {project.name}")
            return project
            
        except ResourceNotFoundError:
            raise RedmineNotFoundError(f"Project {project_id} not found")
        except RedmineError as e:
            self._handle_redmine_error(e, f"getting project {project_id}")
    
    # User Operations
    
    def search_users(self, query: str, limit: int = 25, offset: int = 0) -> List[User]:
        """
        Search users by name, login, or email.
        
        Args:
            query: Search query (name, login, or email)
            limit: Maximum number of users to return
            offset: Number of users to skip
            
        Returns:
            List of User objects
            
        Raises:
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            # Validate parameters
            if not query or not query.strip():
                raise RedmineValidationError("Search query cannot be empty")
            if limit <= 0 or limit > 100:
                raise RedmineValidationError("Limit must be between 1 and 100")
            if offset < 0:
                raise RedmineValidationError("Offset cannot be negative")
            
            query = query.strip()
            
            # Search users in Redmine
            redmine_users = self.redmine.user.filter(name=query, limit=limit, offset=offset)
            
            # Convert to our User models
            users = []
            for redmine_user in redmine_users:
                try:
                    user = self._convert_redmine_user(redmine_user)
                    users.append(user)
                except Exception as e:
                    logger.warning(f"Failed to convert user {redmine_user.id}: {e}")
                    continue
            
            logger.info(f"Found {len(users)} users matching '{query}'")
            return users
            
        except RedmineError as e:
            self._handle_redmine_error(e, f"searching users with query '{query}'")
    
    def get_user(self, user_id: int) -> User:
        """
        Get specific user by ID.
        
        Args:
            user_id: User ID to retrieve
            
        Returns:
            User object
            
        Raises:
            RedmineNotFoundError: If user not found
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            redmine_user = self.redmine.user.get(user_id)
            user = self._convert_redmine_user(redmine_user)
            logger.info(f"Retrieved user {user_id}: {user.login}")
            return user
            
        except ResourceNotFoundError:
            raise RedmineNotFoundError(f"User {user_id} not found")
        except RedmineError as e:
            self._handle_redmine_error(e, f"getting user {user_id}")
    
    def get_current_user(self) -> User:
        """
        Get current authenticated user.
        
        Returns:
            User object for current user
            
        Raises:
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            redmine_user = self.redmine.auth()
            user = self._convert_redmine_user(redmine_user)
            logger.info(f"Retrieved current user: {user.login}")
            return user
            
        except RedmineError as e:
            self._handle_redmine_error(e, "getting current user")    
 
   # Time Entry Operations
    
    def create_time_entry(self, request: CreateTimeEntryRequest) -> TimeEntry:
        """
        Create new time entry.
        
        Args:
            request: Time entry creation request
            
        Returns:
            Created TimeEntry object
            
        Raises:
            RedmineValidationError: If validation fails
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            # Prepare time entry data
            time_entry_data = {
                'hours': request.hours,
                'activity_id': request.activity_id,
                'comments': request.comments,
                'spent_on': request.spent_on.isoformat()
            }
            
            # Add either issue_id or project_id
            if request.issue_id:
                time_entry_data['issue_id'] = request.issue_id
            elif request.project_id:
                time_entry_data['project_id'] = request.project_id
            else:
                raise RedmineValidationError("Either issue_id or project_id must be provided")
            
            # Create time entry
            redmine_time_entry = self.redmine.time_entry.create(**time_entry_data)
            
            # Get the created time entry with full details
            created_time_entry = self.get_time_entry(redmine_time_entry.id)
            logger.info(f"Created time entry {created_time_entry.id}: {created_time_entry.hours} hours")
            return created_time_entry
            
        except ValidationError as e:
            raise RedmineValidationError(f"Time entry validation failed: {e}")
        except RedmineError as e:
            self._handle_redmine_error(e, "creating time entry")
    
    def get_time_entry(self, time_entry_id: int) -> TimeEntry:
        """
        Get specific time entry by ID.
        
        Args:
            time_entry_id: Time entry ID to retrieve
            
        Returns:
            TimeEntry object
            
        Raises:
            RedmineNotFoundError: If time entry not found
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            redmine_time_entry = self.redmine.time_entry.get(time_entry_id)
            time_entry = self._convert_redmine_time_entry(redmine_time_entry)
            logger.info(f"Retrieved time entry {time_entry_id}: {time_entry.hours} hours")
            return time_entry
            
        except ResourceNotFoundError:
            raise RedmineNotFoundError(f"Time entry {time_entry_id} not found")
        except RedmineError as e:
            self._handle_redmine_error(e, f"getting time entry {time_entry_id}")
    
    def get_time_entries(self, filters: Optional[TimeEntryFilter] = None) -> List[TimeEntry]:
        """
        Get list of time entries with optional filtering.
        
        Args:
            filters: Optional filter parameters
            
        Returns:
            List of TimeEntry objects
            
        Raises:
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            # Build filter parameters
            params = {}
            if filters:
                if filters.project_id:
                    params['project_id'] = filters.project_id
                if filters.issue_id:
                    params['issue_id'] = filters.issue_id
                if filters.user_id:
                    params['user_id'] = filters.user_id
                if filters.activity_id:
                    params['activity_id'] = filters.activity_id
                if filters.spent_on:
                    params['spent_on'] = filters.spent_on
                if filters.from_date:
                    params['from'] = filters.from_date.isoformat()
                if filters.to_date:
                    params['to'] = filters.to_date.isoformat()
                
                params['limit'] = filters.limit
                params['offset'] = filters.offset
            else:
                params['limit'] = 25
                params['offset'] = 0
            
            # Get time entries from Redmine
            redmine_time_entries = self.redmine.time_entry.filter(**params)
            
            # Convert to our TimeEntry models
            time_entries = []
            for redmine_time_entry in redmine_time_entries:
                try:
                    time_entry = self._convert_redmine_time_entry(redmine_time_entry)
                    time_entries.append(time_entry)
                except Exception as e:
                    logger.warning(f"Failed to convert time entry {redmine_time_entry.id}: {e}")
                    continue
            
            logger.info(f"Retrieved {len(time_entries)} time entries")
            return time_entries
            
        except RedmineError as e:
            self._handle_redmine_error(e, "getting time entries")
    
    def update_time_entry(self, time_entry_id: int, hours: Optional[float] = None, 
                         comments: Optional[str] = None, activity_id: Optional[int] = None,
                         spent_on: Optional[date] = None) -> TimeEntry:
        """
        Update existing time entry.
        
        Args:
            time_entry_id: Time entry ID to update
            hours: New hours value
            comments: New comments
            activity_id: New activity ID
            spent_on: New spent date
            
        Returns:
            Updated TimeEntry object
            
        Raises:
            RedmineNotFoundError: If time entry not found
            RedmineValidationError: If validation fails
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            # Prepare update data (only include fields that are set)
            update_data = {}
            
            if hours is not None:
                if hours <= 0:
                    raise RedmineValidationError("Hours must be positive")
                if hours > 24:
                    raise RedmineValidationError("Hours cannot exceed 24 per day")
                update_data['hours'] = hours
            
            if comments is not None:
                update_data['comments'] = comments
            
            if activity_id is not None:
                update_data['activity_id'] = activity_id
            
            if spent_on is not None:
                if spent_on > date.today():
                    raise RedmineValidationError("Cannot log time for future dates")
                update_data['spent_on'] = spent_on.isoformat()
            
            # Update time entry
            self.redmine.time_entry.update(time_entry_id, **update_data)
            
            # Get the updated time entry with full details
            updated_time_entry = self.get_time_entry(time_entry_id)
            logger.info(f"Updated time entry {time_entry_id}: {updated_time_entry.hours} hours")
            return updated_time_entry
            
        except ResourceNotFoundError:
            raise RedmineNotFoundError(f"Time entry {time_entry_id} not found")
        except ValidationError as e:
            raise RedmineValidationError(f"Time entry update validation failed: {e}")
        except RedmineError as e:
            self._handle_redmine_error(e, f"updating time entry {time_entry_id}")
    
    def delete_time_entry(self, time_entry_id: int) -> bool:
        """
        Delete time entry.
        
        Args:
            time_entry_id: Time entry ID to delete
            
        Returns:
            True if deletion was successful
            
        Raises:
            RedmineNotFoundError: If time entry not found
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            self.redmine.time_entry.delete(time_entry_id)
            logger.info(f"Deleted time entry {time_entry_id}")
            return True
            
        except ResourceNotFoundError:
            raise RedmineNotFoundError(f"Time entry {time_entry_id} not found")
        except RedmineError as e:
            self._handle_redmine_error(e, f"deleting time entry {time_entry_id}")
    
    # Utility Methods
    
    def get_activities(self) -> List[Dict[str, Any]]:
        """
        Get list of available time entry activities.
        
        Returns:
            List of activity dictionaries
            
        Raises:
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            activities = []
            redmine_activities = self.redmine.enumeration.filter(resource='time_entry_activities')
            
            for activity in redmine_activities:
                activities.append({
                    'id': activity.id,
                    'name': activity.name,
                    'is_default': getattr(activity, 'is_default', False)
                })
            
            logger.info(f"Retrieved {len(activities)} time entry activities")
            return activities
            
        except RedmineError as e:
            self._handle_redmine_error(e, "getting time entry activities")
    
    def get_issue_statuses(self) -> List[Dict[str, Any]]:
        """
        Get list of available issue statuses.
        
        Returns:
            List of status dictionaries
            
        Raises:
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            statuses = []
            redmine_statuses = self.redmine.issue_status.all()
            
            for status in redmine_statuses:
                statuses.append({
                    'id': status.id,
                    'name': status.name,
                    'is_closed': getattr(status, 'is_closed', False),
                    'is_default': getattr(status, 'is_default', False)
                })
            
            logger.info(f"Retrieved {len(statuses)} issue statuses")
            return statuses
            
        except RedmineError as e:
            self._handle_redmine_error(e, "getting issue statuses")
    
    def get_issue_priorities(self) -> List[Dict[str, Any]]:
        """
        Get list of available issue priorities.
        
        Returns:
            List of priority dictionaries
            
        Raises:
            RedmineClientError: If operation fails
        """
        self._ensure_connection()
        
        try:
            priorities = []
            redmine_priorities = self.redmine.enumeration.filter(resource='issue_priorities')
            
            for priority in redmine_priorities:
                priorities.append({
                    'id': priority.id,
                    'name': priority.name,
                    'is_default': getattr(priority, 'is_default', False)
                })
            
            logger.info(f"Retrieved {len(priorities)} issue priorities")
            return priorities
            
        except RedmineError as e:
            self._handle_redmine_error(e, "getting issue priorities")