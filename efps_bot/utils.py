"""
EFPS Bot Utilities Module
========================

Utility functions for the EFPS automation bot.
Includes helper functions for logging, screenshots, notifications, and user interaction.
"""

import os
import sys
import time
import json
import logging
import platform
from pathlib import Path
from datetime import datetime
from typing import Optional, Any

try:
    from plyer import notification
    PLYER_AVAILABLE = True
except ImportError:
    PLYER_AVAILABLE = False


def setup_logging(log_level=logging.INFO, log_file="logs/efps_bot.log"):
    """
    Setup logging configuration for the application.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Path to log file
    """
    # Create logs directory if it doesn't exist
    log_dir = Path(log_file).parent
    log_dir.mkdir(exist_ok=True)
    
    # Configure logging
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            # File handler
            logging.FileHandler(log_file, encoding='utf-8'),
            # Console handler
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Set specific loggers
    logging.getLogger('selenium').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    
    # Log system information
    logger = logging.getLogger(__name__)
    logger.info(f"Logging initialized - Level: {logging.getLevelName(log_level)}")
    logger.info(f"Platform: {platform.system()} {platform.release()}")
    logger.info(f"Python: {sys.version}")
    
    return logger


def load_config() -> dict:
    """
    Load configuration from environment variables.
    
    Returns:
        dict: Configuration dictionary
    """
    from .config import get_config
    
    config = get_config()
    
    return {
        'EFPS_USER': config.EFPS_USER,
        'EFPS_PASS': config.EFPS_PASS,
        'BROWSER_TYPE': config.BROWSER_TYPE,
        'HEADLESS': config.HEADLESS,
        'ELEMENT_TIMEOUT': config.ELEMENT_TIMEOUT,
        'DEBUG_MODE': config.DEBUG_MODE
    }


def save_screenshot(driver, artifacts_dir: Path, filename: str) -> Optional[str]:
    """
    Save a screenshot with proper error handling.
    
    Args:
        driver: Selenium WebDriver
        artifacts_dir: Directory to save screenshot
        filename: Filename for screenshot
        
    Returns:
        str: Path to saved screenshot or None if failed
    """
    try:
        # Ensure artifacts directory exists
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        
        # Create screenshots subdirectory
        screenshots_dir = artifacts_dir / "screenshots"
        screenshots_dir.mkdir(exist_ok=True)
        
        # Add timestamp to filename if not already present
        if not filename.endswith('.png'):
            filename = f"{filename}.png"
        
        filepath = screenshots_dir / filename
        
        # Take screenshot
        driver.save_screenshot(str(filepath))
        
        # Get logger from current module
        logger = logging.getLogger(__name__)
        logger.debug(f"Screenshot saved: {filepath}")
        
        return str(filepath)
        
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Failed to save screenshot: {str(e)}")
        return None


def save_page_source(driver, artifacts_dir: Path, filename: str) -> Optional[str]:
    """
    Save page source HTML with proper error handling.
    
    Args:
        driver: Selenium WebDriver
        artifacts_dir: Directory to save page source
        filename: Filename for page source
        
    Returns:
        str: Path to saved file or None if failed
    """
    try:
        # Ensure artifacts directory exists
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        
        # Create html subdirectory
        html_dir = artifacts_dir / "html"
        html_dir.mkdir(exist_ok=True)
        
        # Add timestamp to filename if not already present
        if not filename.endswith('.html'):
            filename = f"{filename}.html"
        
        filepath = html_dir / filename
        
        # Save page source
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(driver.page_source)
        
        # Get logger from current module
        logger = logging.getLogger(__name__)
        logger.debug(f"Page source saved: {filepath}")
        
        return str(filepath)
        
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Failed to save page source: {str(e)}")
        return None


def notify_operator(message: str, notification_type: str = "info"):
    """
    Send notification to operator via desktop notification and console.
    
    Args:
        message: Message to send
        notification_type: Type of notification (info, warning, error, success)
    """
    try:
        # Console notification
        console_message = f"[{notification_type.upper()}] {message}"
        print(console_message)
        
        # Desktop notification (if plyer is available)
        if PLYER_AVAILABLE:
            # Set icon based on notification type
            icon_map = {
                'info': 'dialog-information',
                'warning': 'dialog-warning', 
                'error': 'dialog-error',
                'success': 'dialog-information'
            }
            
            icon = icon_map.get(notification_type, 'dialog-information')
            
            # Map notification types to urgency
            timeout_map = {
                'info': 5,
                'warning': 10,
                'error': 15,
                'success': 5
            }
            
            timeout = timeout_map.get(notification_type, 5)
            
            notification.notify(
                title=f"EFPS Bot - {notification_type.title()}",
                message=message,
                timeout=timeout,
                app_icon=None  # Could add custom icon path here
            )
        
        # Log the notification
        logger = logging.getLogger(__name__)
        logger.info(f"Notification sent: {message}")
        
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Failed to send notification: {str(e)}")


def wait_for_user_input(prompt: str, timeout: Optional[int] = None) -> bool:
    """
    Wait for user input with optional timeout.
    
    Args:
        prompt: Message to display to user
        timeout: Timeout in seconds (None for no timeout)
        
    Returns:
        bool: True if user confirmed, False if timeout or user declined
    """
    try:
        logger = logging.getLogger(__name__)
        
        # Log the wait request
        logger.info(f"Waiting for user input: {prompt}")
        
        if timeout:
            print(f"\n{prompt}")
            print(f"Timeout: {timeout} seconds")
            
            # Use input() with timeout (simplified version)
            # Note: In a real implementation, you might want to use signal.alarm
            # or a more sophisticated approach for timeout handling
            try:
                user_input = input("Press Enter to continue, or 'n' to skip: ").strip().lower()
                
                if user_input == 'n':
                    logger.info("User skipped the step")
                    return False
                else:
                    logger.info("User confirmed the step")
                    return True
                    
            except KeyboardInterrupt:
                logger.info("User interrupted the process")
                return False
                
        else:
            print(f"\n{prompt}")
            print("Press Enter to continue, or 'n' to skip...")
            
            try:
                user_input = input("> ").strip().lower()
                
                if user_input == 'n':
                    logger.info("User skipped the step")
                    return False
                else:
                    logger.info("User confirmed the step")
                    return True
                    
            except KeyboardInterrupt:
                logger.info("User interrupted the process")
                return False
                
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Error waiting for user input: {str(e)}")
        return False


def create_artifact_summary(artifacts_dir: Path) -> dict:
    """
    Create a summary of all artifacts generated during the run.
    
    Args:
        artifacts_dir: Directory containing artifacts
        
    Returns:
        dict: Summary of artifacts
    """
    try:
        summary = {
            'timestamp': datetime.now().isoformat(),
            'artifacts': []
        }
        
        if not artifacts_dir.exists():
            return summary
        
        # Scan all files in artifacts directory
        for file_path in artifacts_dir.rglob('*'):
            if file_path.is_file():
                stat = file_path.stat()
                artifact_info = {
                    'path': str(file_path.relative_to(artifacts_dir)),
                    'filename': file_path.name,
                    'size': stat.st_size,
                    'created': datetime.fromtimestamp(stat.st_ctime).isoformat()
                }
                summary['artifacts'].append(artifact_info)
        
        # Save summary
        summary_file = artifacts_dir / "run_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2)
        
        logger = logging.getLogger(__name__)
        logger.info(f"Artifact summary created: {summary_file}")
        
        return summary
        
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Failed to create artifact summary: {str(e)}")
        return {'timestamp': datetime.now().isoformat(), 'artifacts': []}


def retry_on_failure(max_attempts: int = 3, delay: float = 1.0, backoff: float = 2.0):
    """
    Decorator for retrying functions on failure.
    
    Args:
        max_attempts: Maximum number of attempts
        delay: Initial delay between attempts
        backoff: Multiplier for delay on each attempt
        
    Returns:
        Decorated function
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            attempt = 1
            current_delay = delay
            
            while attempt <= max_attempts:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    logger = logging.getLogger(__name__)
                    
                    if attempt == max_attempts:
                        logger.error(f"Function {func.__name__} failed after {max_attempts} attempts: {str(e)}")
                        raise
                    
                    logger.warning(f"Function {func.__name__} failed (attempt {attempt}/{max_attempts}): {str(e)}")
                    logger.info(f"Retrying in {current_delay} seconds...")
                    
                    time.sleep(current_delay)
                    current_delay *= backoff
                    attempt += 1
            
        return wrapper
    return decorator


def get_system_info() -> dict:
    """
    Get comprehensive system information.
    
    Returns:
        dict: System information
    """
    return {
        'platform': platform.system(),
        'platform_release': platform.release(),
        'platform_version': platform.version(),
        'architecture': platform.machine(),
        'processor': platform.processor(),
        'python_version': sys.version,
        'python_executable': sys.executable,
        'current_directory': os.getcwd(),
        'environment_variables': dict(os.environ),
        'working_directory': os.getcwd()
    }


def validate_environment() -> dict:
    """
    Validate that the environment is properly set up.
    
    Returns:
        dict: Validation results
    """
    logger = logging.getLogger(__name__)
    results = {
        'valid': True,
        'errors': [],
        'warnings': []
    }
    
    try:
        # Check Python version
        if sys.version_info < (3, 10):
            results['errors'].append("Python 3.10+ is required")
            results['valid'] = False
        
        # Check required directories
        required_dirs = ['logs', 'artifacts', 'cookies']
        for dir_name in required_dirs:
            dir_path = Path(dir_name)
            if not dir_path.exists():
                dir_path.mkdir(exist_ok=True)
                logger.info(f"Created directory: {dir_name}")
        
        # Check environment variables
        from .config import get_config
        try:
            config = get_config()
            if not config.EFPS_USER:
                results['errors'].append("EFPS_USER environment variable not set")
                results['valid'] = False
            if not config.EFPS_PASS:
                results['errors'].append("EFPS_PASS environment variable not set")
                results['valid'] = False
        except Exception as e:
            results['errors'].append(f"Configuration error: {str(e)}")
            results['valid'] = False
        
        # Check optional dependencies
        try:
            import selenium
            logger.info(f"Selenium version: {selenium.__version__}")
        except ImportError:
            results['errors'].append("Selenium not installed")
            results['valid'] = False
        
        try:
            from webdriver_manager.chrome import ChromeDriverManager
            logger.info("WebDriver Manager available")
        except ImportError:
            results['warnings'].append("WebDriver Manager not installed")
        
        if PLYER_AVAILABLE:
            logger.info("Desktop notifications available")
        else:
            results['warnings'].append("Desktop notifications not available (install plyer)")
        
    except Exception as e:
        results['errors'].append(f"Validation error: {str(e)}")
        results['valid'] = False
    
    return results


def format_duration(seconds: float) -> str:
    """
    Format duration in human-readable format.
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        str: Formatted duration
    """
    if seconds < 60:
        return f"{seconds:.1f} seconds"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f} minutes"
    else:
        hours = seconds / 3600
        return f"{hours:.1f} hours"


def clean_old_artifacts(max_age_days: int = 30):
    """
    Clean up old artifacts to save disk space.
    
    Args:
        max_age_days: Maximum age of artifacts in days
    """
    try:
        logger = logging.getLogger(__name__)
        artifacts_dir = Path("artifacts")
        
        if not artifacts_dir.exists():
            return
        
        cutoff_time = time.time() - (max_age_days * 24 * 3600)
        cleaned_count = 0
        
        for item in artifacts_dir.iterdir():
            if item.is_dir():
                # Check directory modification time
                if item.stat().st_mtime < cutoff_time:
                    import shutil
                    shutil.rmtree(item)
                    cleaned_count += 1
                    logger.info(f"Cleaned old artifacts directory: {item.name}")
        
        logger.info(f"Cleaned {cleaned_count} old artifact directories")
        
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Failed to clean old artifacts: {str(e)}")


class Timer:
    """Context manager for timing operations."""
    
    def __init__(self, name: str = "Operation"):
        self.name = name
        self.start_time = None
        self.end_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = time.time()
        duration = self.end_time - self.start_time
        logger = logging.getLogger(__name__)
        logger.info(f"{self.name} completed in {format_duration(duration)}")
    
    @property
    def elapsed(self) -> float:
        """Get elapsed time in seconds."""
        if self.end_time:
            return self.end_time - self.start_time
        elif self.start_time:
            return time.time() - self.start_time
        return 0.0