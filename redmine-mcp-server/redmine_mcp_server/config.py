"""
Configuration management for Redmine MCP Server.

This module handles loading and validating configuration from environment variables.
"""

import os
from typing import Optional
from dataclasses import dataclass


@dataclass
class RedmineConfig:
    """Configuration for Redmine connection and server settings."""
    
    url: str
    api_key: str
    timeout: int = 30
    default_project: Optional[str] = None
    log_level: str = "INFO"
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        self._validate_url()
        self._validate_api_key()
        self._validate_timeout()
        self._validate_log_level()
    
    def _validate_url(self):
        """Validate Redmine server URL."""
        if not self.url:
            raise ValueError("REDMINE_URL is required")
        
        if not self.url.startswith(('http://', 'https://')):
            raise ValueError("REDMINE_URL must start with http:// or https://")
        
        # Remove trailing slash for consistency
        self.url = self.url.rstrip('/')
    
    def _validate_api_key(self):
        """Validate Redmine API key."""
        if not self.api_key:
            raise ValueError("REDMINE_API_KEY is required")
        
        if len(self.api_key) < 10:
            raise ValueError("REDMINE_API_KEY appears to be too short")
    
    def _validate_timeout(self):
        """Validate timeout setting."""
        if self.timeout <= 0:
            raise ValueError("REDMINE_TIMEOUT must be positive")
        
        if self.timeout > 300:  # 5 minutes max
            raise ValueError("REDMINE_TIMEOUT must not exceed 300 seconds")
    
    def _validate_log_level(self):
        """Validate log level setting."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if self.log_level.upper() not in valid_levels:
            raise ValueError(f"LOG_LEVEL must be one of: {', '.join(valid_levels)}")
        
        self.log_level = self.log_level.upper()


def load_config() -> RedmineConfig:
    """
    Load configuration from environment variables.
    
    Returns:
        RedmineConfig: Validated configuration object
        
    Raises:
        ValueError: If required configuration is missing or invalid
    """
    # Required settings
    url = os.getenv("REDMINE_URL")
    api_key = os.getenv("REDMINE_API_KEY")
    
    # Optional settings with defaults
    timeout = int(os.getenv("REDMINE_TIMEOUT", "30"))
    default_project = os.getenv("REDMINE_DEFAULT_PROJECT")
    log_level = os.getenv("LOG_LEVEL", "INFO")
    
    return RedmineConfig(
        url=url or "",
        api_key=api_key or "",
        timeout=timeout,
        default_project=default_project,
        log_level=log_level
    )


def get_config() -> RedmineConfig:
    """
    Get the current configuration.
    
    This function loads and caches the configuration on first call.
    
    Returns:
        RedmineConfig: The current configuration
    """
    if not hasattr(get_config, '_config'):
        get_config._config = load_config()
    
    return get_config._config


def reload_config() -> RedmineConfig:
    """
    Reload configuration from environment variables.
    
    This forces a fresh load of configuration, useful for testing
    or when environment variables have changed.
    
    Returns:
        RedmineConfig: The reloaded configuration
    """
    if hasattr(get_config, '_config'):
        delattr(get_config, '_config')
    
    return get_config()