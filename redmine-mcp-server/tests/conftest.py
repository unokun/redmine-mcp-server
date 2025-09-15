"""
Pytest configuration and shared fixtures.

This module provides common test configuration and fixtures
used across all test modules.
"""

import pytest
import asyncio
from unittest.mock import Mock
from datetime import datetime, date

# Configure asyncio for pytest
@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# Common test data fixtures
@pytest.fixture
def mock_datetime():
    """Mock datetime for consistent testing."""
    return datetime(2023, 1, 1, 12, 0, 0)


@pytest.fixture
def mock_date():
    """Mock date for consistent testing."""
    return date(2023, 1, 1)


@pytest.fixture
def mock_redmine_response():
    """Mock Redmine API response structure."""
    return {
        'issues': [],
        'total_count': 0,
        'offset': 0,
        'limit': 25
    }


# Test environment setup
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "asyncio: mark test as async"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )


# Test collection configuration
def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers based on test names."""
    for item in items:
        # Add asyncio marker to async tests
        if asyncio.iscoroutinefunction(item.function):
            item.add_marker(pytest.mark.asyncio)
        
        # Add integration marker to integration tests
        if "integration" in item.name or "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
        
        # Add slow marker to potentially slow tests
        if any(keyword in item.name.lower() for keyword in ["server", "client", "connection"]):
            item.add_marker(pytest.mark.slow)