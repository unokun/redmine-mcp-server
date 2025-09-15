# Redmine MCP Server

A Model Context Protocol (MCP) server that enables AI assistants to interact with Redmine project management systems through the Redmine REST API.

## Overview

This MCP server provides tools for managing Redmine issues, projects, users, and time entries, allowing AI assistants to:

- List and search issues with filtering options
- Create and update issues
- Retrieve project information
- Search for users
- Create and manage time entries
- Access comprehensive issue details including custom fields

## Features

- **Issue Management**: Create, read, update, and list issues with full filtering support
- **Project Operations**: List and retrieve project information
- **User Management**: Search for users by name, login, or email
- **Time Tracking**: Create and list time entries for issues and projects
- **Error Handling**: Comprehensive error handling with detailed error messages
- **Data Validation**: Input validation using Pydantic models
- **Async Support**: Full async/await support for optimal performance

## Installation

### Prerequisites

- Python 3.8 or higher
- [uv](https://docs.astral.sh/uv/) package manager
- Access to a Redmine server with API enabled
- Valid Redmine API key

### Install uv (if not already installed)

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# Or using pip
pip install uv
```

### Install the MCP Server

1. Clone the repository:
```bash
git clone <repository-url>
cd redmine-mcp-server
```

2. Install dependencies:
```bash
uv sync
```

## Configuration

### Environment Variables

The server requires the following environment variables:

- `REDMINE_URL`: Your Redmine server URL (e.g., `https://redmine.example.com`)
- `REDMINE_API_KEY`: Your Redmine API key

Optional environment variables:

- `REDMINE_TIMEOUT`: API request timeout in seconds (default: 30)
- `REDMINE_DEFAULT_PROJECT`: Default project identifier
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL) (default: INFO)

### Getting Your Redmine API Key

1. Log into your Redmine instance
2. Go to "My account" (top right corner)
3. Click on "Show" next to "API access key" on the right sidebar
4. Copy the displayed API key

## MCP Configuration

Add the server to your MCP settings file:

### For Kiro

Create or update `.kiro/settings/mcp.json`:

```json
{
  "mcpServers": {
    "redmine": {
      "command": "uv",
      "args": ["run", "python", "-m", "redmine_mcp_server"],
      "cwd": "/path/to/redmine-mcp-server",
      "env": {
        "REDMINE_URL": "https://your-redmine-server.com",
        "REDMINE_API_KEY": "your-api-key-here"
      }
    }
  }
}
```

### For Claude Desktop

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "redmine": {
      "command": "uv",
      "args": ["run", "python", "-m", "redmine_mcp_server"],
      "cwd": "/path/to/redmine-mcp-server",
      "env": {
        "REDMINE_URL": "https://your-redmine-server.com",
        "REDMINE_API_KEY": "your-api-key-here"
      }
    }
  }
}
```

## Usage

Once configured, the MCP server provides the following tools:

### Issue Management

- **list_issues**: List issues with optional filtering
  - Filter by project, status, assignee, author, priority
  - Support for pagination and text search
  
- **get_issue**: Get detailed information about a specific issue
  - Includes all issue fields, custom fields, and relationships
  
- **create_issue**: Create a new issue
  - Specify project, subject, description, and optional fields
  
- **update_issue**: Update an existing issue
  - Modify any issue field and add update notes

### Project Operations

- **list_projects**: List all accessible projects
  - Includes project details and status information

### User Management

- **search_users**: Search for users
  - Search by name, login, or email address

### Time Tracking

- **create_time_entry**: Log time against issues or projects
  - Specify hours, activity type, and optional comments
  
- **list_time_entries**: List time entries with filtering
  - Filter by project, issue, user, activity, or date range

## Examples

### List Recent Issues

```
List the 10 most recent issues in project ID 1
```

### Create a New Issue

```
Create a new issue in project "web-app" with subject "Fix login bug" and description "Users cannot log in with special characters in password"
```

### Log Time

```
Log 4 hours of development work on issue #123 with comment "Implemented user authentication"
```

### Search Users

```
Find users with "john" in their name
```

## Development

### Running Tests

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=redmine_mcp_server

# Run specific test file
uv run pytest tests/test_config.py -v
```

### Code Formatting

```bash
# Format code
uv run black redmine_mcp_server tests

# Type checking
uv run mypy redmine_mcp_server
```

### Running the Server Directly

For development and testing:

```bash
# Set environment variables
export REDMINE_URL="https://your-redmine-server.com"
export REDMINE_API_KEY="your-api-key"

# Run the server
uv run python -m redmine_mcp_server
```

## Troubleshooting

### Common Issues

#### Authentication Errors

**Error**: `Invalid API key or insufficient permissions`

**Solutions**:
- Verify your API key is correct
- Ensure your Redmine user has appropriate permissions
- Check that API access is enabled in Redmine settings

#### Connection Errors

**Error**: `Failed to connect to Redmine server`

**Solutions**:
- Verify the Redmine URL is correct and accessible
- Check network connectivity
- Ensure Redmine server is running
- Verify SSL certificates if using HTTPS

#### Permission Errors

**Error**: `Access denied` or `Insufficient permissions`

**Solutions**:
- Check your Redmine user permissions
- Ensure you have access to the projects you're trying to access
- Verify your user role has the necessary permissions

### Debug Mode

Enable debug logging for more detailed error information:

```bash
export LOG_LEVEL=DEBUG
```

### Testing Connection

You can test your connection by running:

```bash
uv run python -c "
from redmine_mcp_server.config import load_config
from redmine_mcp_server.redmine_client import RedmineClient

config = load_config()
client = RedmineClient(config)
result = client.test_connection()
print(result)
"
```

## API Reference

### Configuration

The server uses the following configuration model:

```python
@dataclass
class RedmineConfig:
    url: str              # Redmine server URL
    api_key: str          # API key for authentication
    timeout: int = 30     # Request timeout in seconds
    default_project: Optional[str] = None  # Default project
    log_level: str = "INFO"  # Logging level
```

### Data Models

The server uses Pydantic models for data validation:

- `Issue`: Represents a Redmine issue/ticket
- `Project`: Represents a Redmine project
- `User`: Represents a Redmine user
- `TimeEntry`: Represents a time entry
- Various filter and request models for API operations

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Run the test suite
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:

1. Check the troubleshooting section above
2. Review the Redmine API documentation
3. Open an issue on the project repository

## Changelog

### Version 0.1.0

- Initial release
- Basic issue management (CRUD operations)
- Project listing
- User search
- Time entry management
- Comprehensive error handling
- Full test coverage