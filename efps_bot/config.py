"""
EFPS Bot Configuration Module
============================

Manages configuration settings, environment variables, and secrets.
"""

import os
from pathlib import Path
from typing import Dict, Optional
from dotenv import load_dotenv


class EFPSConfig:
    """
    Configuration manager for EFPS bot settings.
    
    Handles loading of environment variables, providing defaults,
    and validating required configuration.
    """
    
    # EFPS Portal Configuration
    EFPS_URL = "https://efps.gujarat.gov.in/loginroutingmanager/"
    LOGIN_PAGE_URL = "https://efps.gujarat.gov.in/loginroutingmanager/Login"
    
    # Real selectors based on actual EFPS portal HTML
    # Initial page login button selector
    INITIAL_LOGIN_BTN = 'a[href="#"][id="btnlogin"]'  # From HTML: <a href="#" id="btnlogin" onclick="location.href='/loginroutingmanager/Login'">
    
    SSO_LOGIN_SELECTOR = 'input[name="userMailId"]'  # From HTML: name="userMailId"
    PASSWORD_SELECTOR = 'input[name="userPassword"]'  # From HTML: name="userPassword"
    CAPTCHA_SELECTOR = 'input[name="clientCaptcha"]'  # From HTML: name="clientCaptcha"
    AUTH_DROPDOWN = 'select[name="AuthType"]'  # From HTML: name="AuthType", id="AuthType"
    LOGIN_BTN = 'button[id="btnlogin"]'  # From HTML: id="btnlogin"

    # FPSUID field that appears after login
    FPSUID_SELECTOR = 'input[name="fpsUserId"]'  # From HTML: name="fpsUserId", id="txtfpsuserid"
    AUTHENTICATION_BTN = 'button[id="btnLogin"]'  # From HTML: id="btnLogin", text="Authentication"
    
    # Device handling selectors
    DEVICE_LIST_ROWS = 'ul#devices li, table#devices tr'  # TODO: UPDATE SELECTOR
    CHECKBOX_CAPTURE = 'input[type="checkbox"].enable-capture'  # TODO: UPDATE SELECTOR
    CAPTURE_BTN = 'button#captureBiometric'             # TODO: UPDATE SELECTOR
    
    # Post-login selectors
    RDSERVICE_LINK = 'a[href*="rdservice"]'           # TODO: UPDATE SELECTOR
    GO_HOME_BTN = 'button:contains("Go to Home")'     # TODO: UPDATE SELECTOR
    MODAL_CLOSE = 'button[aria-label="Close"], .modal .close'  # TODO: UPDATE SELECTOR
    HEADER_FILE = 'header a:contains("File")'         # TODO: UPDATE SELECTOR
    
    # Login state detection
    LOGGED_IN_INDICATORS = [
        '.dashboard',           # Dashboard elements
        '.welcome-message',     # Welcome messages
        '#user-menu',           # User menu
        '.logout-btn',          # Logout button
        '.header-nav',          # Navigation header
    ]
    
    def __init__(self, env_file: Optional[str] = None):
        """
        Initialize configuration and load environment variables.
        
        Args:
            env_file (str): Path to .env file (optional)
        """
        # Load environment variables
        if env_file:
            load_dotenv(env_file)
        else:
            # Look for .env file in project root
            env_path = Path(__file__).parent.parent / ".env"
            if env_path.exists():
                load_dotenv(env_path)
        
        self.logger = self._setup_logger()
        
        # Load configuration values
        self._load_config()

        # Load FPSUID from environment
        self.FPSUID = self._get_env('FPSUID', '2738')
    
    def _setup_logger(self):
        """Setup logger for configuration module."""
        import logging
        return logging.getLogger(__name__)
    
    def _load_config(self):
        """Load and validate configuration from environment variables."""
        
        # Credentials (required)
        self.EFPS_USER = self._get_required_env('EFPS_USER')
        self.EFPS_PASS = self._get_required_env('EFPS_PASS')
        
        # Optional configuration
        self.BROWSER_TYPE = self._get_env('BROWSER_TYPE', 'auto')
        self.HEADLESS = self._get_env('HEADLESS', 'false').lower() == 'true'
        self.PROFILE_DIR = self._get_env('PROFILE_DIR', None)
        
        # Timeout configuration
        self.ELEMENT_TIMEOUT = int(self._get_env('ELEMENT_TIMEOUT', '20'))
        self.PAGE_LOAD_TIMEOUT = int(self._get_env('PAGE_LOAD_TIMEOUT', '30'))
        self.RETRY_ATTEMPTS = int(self._get_env('RETRY_ATTEMPTS', '3'))
        
        # Biometric configuration
        self.DEVICE_WAIT_TIMEOUT = int(self._get_env('DEVICE_WAIT_TIMEOUT', '60'))
        self.BIOMETRIC_RETRY_LIMIT = int(self._get_env('BIOMETRIC_RETRY_LIMIT', '3'))
        
        # Notification configuration
        self.ENABLE_NOTIFICATIONS = self._get_env('ENABLE_NOTIFICATIONS', 'true').lower() == 'true'
        
        # Debug configuration
        self.DEBUG_MODE = self._get_env('DEBUG_MODE', 'false').lower() == 'true'
        self.SAVE_SCREENSHOTS = self._get_env('SAVE_SCREENSHOTS', 'true').lower() == 'true'
        self.SAVE_PAGE_SOURCE = self._get_env('SAVE_PAGE_SOURCE', 'true').lower() == 'true'
        
        self.logger.info("Configuration loaded successfully")
    
    def _get_required_env(self, key: str) -> str:
        """
        Get required environment variable.
        
        Args:
            key (str): Environment variable name
            
        Returns:
            str: Environment variable value
            
        Raises:
            ValueError: If environment variable is not set
        """
        value = os.getenv(key)
        if not value:
            raise ValueError(f"Required environment variable {key} is not set")
        return value
    
    def _get_env(self, key: str, default: str = None) -> str:
        """
        Get optional environment variable with default.
        
        Args:
            key (str): Environment variable name
            default (str): Default value if not set
            
        Returns:
            str: Environment variable value or default
        """
        return os.getenv(key, default)
    
    def get_authentication_type_options(self) -> Dict[str, str]:
        """
        Get available authentication type options for dropdown.
        
        Returns:
            Dict[str, str]: Mapping of value to display text
        """
        return {
            'biometric': 'Biometric',
            'password': 'Password Only',
            'smartcard': 'Smart Card'
        }
    
    def get_timeout_config(self) -> Dict[str, int]:
        """
        Get timeout configuration for different operations.
        
        Returns:
            Dict[str, int]: Timeout values in seconds
        """
        return {
            'element_wait': self.ELEMENT_TIMEOUT,
            'page_load': self.PAGE_LOAD_TIMEOUT,
            'device_wait': self.DEVICE_WAIT_TIMEOUT,
            'biometric_retry': self.BIOMETRIC_RETRY_LIMIT
        }
    
    def validate_config(self) -> bool:
        """
        Validate the current configuration.
        
        Returns:
            bool: True if configuration is valid
        """
        try:
            # Test required values
            assert self.EFPS_USER, "EFPS_USER not set"
            assert self.EFPS_PASS, "EFPS_PASS not set"
            assert self.ELEMENT_TIMEOUT > 0, "Invalid element timeout"
            assert self.PAGE_LOAD_TIMEOUT > 0, "Invalid page load timeout"
            assert self.RETRY_ATTEMPTS >= 0, "Invalid retry attempts"
            
            # Test selector validity (basic check)
            assert self.SSO_LOGIN_SELECTOR, "SSO login selector not set"
            assert self.PASSWORD_SELECTOR, "Password selector not set"
            
            self.logger.info("Configuration validation passed")
            return True
            
        except AssertionError as e:
            self.logger.error(f"Configuration validation failed: {str(e)}")
            return False
    
    def print_config_summary(self):
        """Print a summary of the current configuration (without sensitive data)."""
        print("EFPS Bot Configuration Summary:")
        print("=" * 40)
        print(f"Portal URL: {self.EFPS_URL}")
        print(f"Browser Type: {self.BROWSER_TYPE}")
        print(f"Headless Mode: {self.HEADLESS}")
        print(f"Element Timeout: {self.ELEMENT_TIMEOUT}s")
        print(f"Page Load Timeout: {self.PAGE_LOAD_TIMEOUT}s")
        print(f"Retry Attempts: {self.RETRY_ATTEMPTS}")
        print(f"Device Wait Timeout: {self.DEVICE_WAIT_TIMEOUT}s")
        print(f"Biometric Retry Limit: {self.BIOMETRIC_RETRY_LIMIT}")
        print(f"Debug Mode: {self.DEBUG_MODE}")
        print(f"Save Screenshots: {self.SAVE_SCREENSHOTS}")
        print(f"Enable Notifications: {self.ENABLE_NOTIFICATIONS}")
        print(f"Profile Directory: {self.PROFILE_DIR or 'Default'}")
        print("=" * 40)


# Global configuration instance
config = None


def get_config() -> EFPSConfig:
    """
    Get global configuration instance.
    
    Returns:
        EFPSConfig: Global configuration instance
    """
    global config
    if config is None:
        config = EFPSConfig()
    return config


def reload_config(env_file: Optional[str] = None) -> EFPSConfig:
    """
    Reload configuration with optional new environment file.
    
    Args:
        env_file (str): Optional path to new .env file
        
    Returns:
        EFPSConfig: Reloaded configuration instance
    """
    global config
    config = EFPSConfig(env_file)
    return config