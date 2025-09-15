"""
Unit tests for configuration management.

Tests the RedmineConfig class and configuration loading functionality.
"""

import os
import pytest
from unittest.mock import patch

from redmine_mcp_server.config import RedmineConfig, load_config, get_config, reload_config


class TestRedmineConfig:
    """Test cases for RedmineConfig class."""
    
    def test_valid_config_creation(self):
        """Test creating a valid configuration."""
        config = RedmineConfig(
            url="https://redmine.example.com",
            api_key="test_api_key_1234567890"
        )
        
        assert config.url == "https://redmine.example.com"
        assert config.api_key == "test_api_key_1234567890"
        assert config.timeout == 30
        assert config.default_project is None
        assert config.log_level == "INFO"
    
    def test_url_validation_missing(self):
        """Test URL validation when URL is missing."""
        with pytest.raises(ValueError, match="REDMINE_URL is required"):
            RedmineConfig(url="", api_key="test_api_key_1234567890")
    
    def test_url_validation_invalid_scheme(self):
        """Test URL validation with invalid scheme."""
        with pytest.raises(ValueError, match="REDMINE_URL must start with http:// or https://"):
            RedmineConfig(url="ftp://redmine.example.com", api_key="test_api_key_1234567890")
    
    def test_url_trailing_slash_removal(self):
        """Test that trailing slash is removed from URL."""
        config = RedmineConfig(
            url="https://redmine.example.com/",
            api_key="test_api_key_1234567890"
        )
        assert config.url == "https://redmine.example.com"
    
    def test_api_key_validation_missing(self):
        """Test API key validation when key is missing."""
        with pytest.raises(ValueError, match="REDMINE_API_KEY is required"):
            RedmineConfig(url="https://redmine.example.com", api_key="")
    
    def test_api_key_validation_too_short(self):
        """Test API key validation when key is too short."""
        with pytest.raises(ValueError, match="REDMINE_API_KEY appears to be too short"):
            RedmineConfig(url="https://redmine.example.com", api_key="short")
    
    def test_timeout_validation_negative(self):
        """Test timeout validation with negative value."""
        with pytest.raises(ValueError, match="REDMINE_TIMEOUT must be positive"):
            RedmineConfig(
                url="https://redmine.example.com",
                api_key="test_api_key_1234567890",
                timeout=-1
            )
    
    def test_timeout_validation_too_large(self):
        """Test timeout validation with too large value."""
        with pytest.raises(ValueError, match="REDMINE_TIMEOUT must not exceed 300 seconds"):
            RedmineConfig(
                url="https://redmine.example.com",
                api_key="test_api_key_1234567890",
                timeout=400
            )
    
    def test_log_level_validation_invalid(self):
        """Test log level validation with invalid level."""
        with pytest.raises(ValueError, match="LOG_LEVEL must be one of"):
            RedmineConfig(
                url="https://redmine.example.com",
                api_key="test_api_key_1234567890",
                log_level="INVALID"
            )
    
    def test_log_level_case_normalization(self):
        """Test that log level is normalized to uppercase."""
        config = RedmineConfig(
            url="https://redmine.example.com",
            api_key="test_api_key_1234567890",
            log_level="debug"
        )
        assert config.log_level == "DEBUG"


class TestConfigLoading:
    """Test cases for configuration loading functions."""
    
    @patch.dict(os.environ, {
        'REDMINE_URL': 'https://test.redmine.com',
        'REDMINE_API_KEY': 'test_key_1234567890',
        'REDMINE_TIMEOUT': '60',
        'REDMINE_DEFAULT_PROJECT': 'test-project',
        'LOG_LEVEL': 'DEBUG'
    })
    def test_load_config_from_env(self):
        """Test loading configuration from environment variables."""
        config = load_config()
        
        assert config.url == "https://test.redmine.com"
        assert config.api_key == "test_key_1234567890"
        assert config.timeout == 60
        assert config.default_project == "test-project"
        assert config.log_level == "DEBUG"
    
    @patch.dict(os.environ, {
        'REDMINE_URL': 'https://test.redmine.com',
        'REDMINE_API_KEY': 'test_key_1234567890'
    }, clear=True)
    def test_load_config_defaults(self):
        """Test loading configuration with default values."""
        config = load_config()
        
        assert config.url == "https://test.redmine.com"
        assert config.api_key == "test_key_1234567890"
        assert config.timeout == 30
        assert config.default_project is None
        assert config.log_level == "INFO"
    
    @patch.dict(os.environ, {}, clear=True)
    def test_load_config_missing_required(self):
        """Test loading configuration with missing required values."""
        with pytest.raises(ValueError, match="REDMINE_URL is required"):
            load_config()
    
    @patch('redmine_mcp_server.config.load_config')
    def test_get_config_caching(self, mock_load_config):
        """Test that get_config caches the configuration."""
        mock_config = RedmineConfig(
            url="https://test.redmine.com",
            api_key="test_key_1234567890"
        )
        mock_load_config.return_value = mock_config
        
        # Clear any existing cache
        if hasattr(get_config, '_config'):
            delattr(get_config, '_config')
        
        # First call should load config
        config1 = get_config()
        assert config1 == mock_config
        assert mock_load_config.call_count == 1
        
        # Second call should use cached config
        config2 = get_config()
        assert config2 == mock_config
        assert mock_load_config.call_count == 1  # Still 1, not called again
    
    @patch('redmine_mcp_server.config.load_config')
    def test_reload_config(self, mock_load_config):
        """Test that reload_config forces a fresh load."""
        mock_config1 = RedmineConfig(
            url="https://test1.redmine.com",
            api_key="test_key_1234567890"
        )
        mock_config2 = RedmineConfig(
            url="https://test2.redmine.com",
            api_key="test_key_0987654321"
        )
        
        mock_load_config.side_effect = [mock_config1, mock_config2]
        
        # Clear any existing cache
        if hasattr(get_config, '_config'):
            delattr(get_config, '_config')
        
        # First call
        config1 = get_config()
        assert config1 == mock_config1
        
        # Reload should force fresh load
        config2 = reload_config()
        assert config2 == mock_config2
        assert mock_load_config.call_count == 2