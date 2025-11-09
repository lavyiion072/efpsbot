"""
EFPS Bot Main Automation Module
===============================

Main orchestration class that coordinates the entire automation flow.
"""

import time
import logging
from datetime import datetime
from pathlib import Path

from selenium.webdriver.common.by import By

from .browser_manager import BrowserManager
from .login import LoginManager
from .device_handler import DeviceHandler
from .post_login import PostLoginManager
from .config import EFPSConfig
from .utils import save_screenshot, save_page_source, notify_operator


class EFPSBot:
    """
    Main EFPS automation bot that orchestrates the entire flow.
    
    This class manages the complete automation flow from login to post-login
    navigation, including handling of CAPTCHA, biometric authentication, and
    various edge cases.
    """
    
    def __init__(self, headless=False, profile_dir=None, force_login=False, debug=False, keep_browser_open=False, browser="auto"):
        """
        Initialize the EFPS Bot.

        Args:
            headless (bool): Run browser in headless mode
            profile_dir (str): Path to persistent browser profile
            force_login (bool): Force new login, ignore saved cookies
            debug (bool): Enable debug logging
            keep_browser_open (bool): Keep browser open after completion
        """
        self.config = EFPSConfig()
        self.logger = logging.getLogger(__name__)

        self.force_login = force_login
        self.debug = debug
        self.keep_browser_open = keep_browser_open

        # Create artifacts directory with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.artifacts_dir = Path("artifacts") / f"run_{timestamp}"
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)

        self.logger.info(f"EFPS Bot initialized. Artifacts will be saved to: {self.artifacts_dir}")

        # Resolve effective runtime settings from args or .env config
        effective_headless = headless or self.config.HEADLESS
        effective_profile = profile_dir or self.config.PROFILE_DIR
        effective_browser = browser if browser != "auto" else self.config.BROWSER_TYPE

        # Initialize components
        self.browser_manager = BrowserManager(
            headless=effective_headless,
            profile_dir=effective_profile,
            artifacts_dir=self.artifacts_dir,
            browser=effective_browser
        )
        self.login_manager = LoginManager(self.browser_manager, self.config)
        self.device_handler = DeviceHandler(self.browser_manager, self.config)
        self.post_login_manager = PostLoginManager(self.browser_manager, self.config)
    
    def run(self):
        """
        Execute the complete EFPS automation flow.
        
        Returns:
            bool: True if automation completed successfully, False otherwise
        """
        try:
            self.logger.info("=" * 60)
            self.logger.info("Starting EFPS automation flow")
            self.logger.info("=" * 60)
            
            # Step 1: Initialize browser
            if not self._initialize_browser():
                return False
            
            # Step 2: Try to load existing session
            if not self.force_login and self._try_restore_session():
                self.logger.info("Successfully restored existing session")
                # Skip to post-login navigation
                return self._navigate_post_login()
            
            # Step 3: Perform login flow
            if not self._perform_login():
                return False

            # Step 4: Handle FPSUID authentication if present
            if not self._handle_fpsuid_auth():
                return False

            # Step 5: Handle authentication type selection and login
            if not self._handle_auth_type_selection():
                return False

            # Step 6: Handle biometric authentication
            if not self._handle_biometric_auth():
                return False

            # Step 7: Save session cookies
            self._save_session()

            # Step 8: Post-login navigation
            return self._navigate_post_login()
            
        except Exception as e:
            self.logger.error(f"Error in automation flow: {str(e)}", exc_info=True)
            if hasattr(self, 'browser_manager') and hasattr(self.browser_manager, 'driver'):
                save_screenshot(self.browser_manager.driver, self.artifacts_dir, "error_final")
            return False
        
        finally:
            # Only cleanup if not keeping browser open
            if not self.keep_browser_open:
                self.cleanup()
            else:
                self.logger.info("Keeping browser open for debugging...")
    
    def _initialize_browser(self):
        """Initialize the browser and set up WebDriver."""
        try:
            self.logger.info("Initializing browser...")
            self.browser_manager.initialize_driver()
            
            # Save initial screenshot
            save_screenshot(
                self.browser_manager.driver, 
                self.artifacts_dir, 
                "01_browser_initialized"
            )
            
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize browser: {str(e)}")
            return False
    
    def _try_restore_session(self):
        """Try to restore existing session from saved cookies."""
        try:
            self.logger.info("Attempting to restore session from cookies...")
            
            # Navigate to initial page first
            self.browser_manager.navigate_to(self.config.EFPS_URL)
            
            # Try to load cookies
            if not self.browser_manager.load_cookies():
                self.logger.info("No saved cookies found or cookies invalid")
                return False
            
            # Navigate to login page
            self.browser_manager.navigate_to(self.config.LOGIN_PAGE_URL)
            
            # Wait a bit for page to load
            time.sleep(3)
            
            # Take screenshot to see current state
            save_screenshot(
                self.browser_manager.driver,
                self.artifacts_dir,
                "02_session_restoration_attempt"
            )
            
            # Check if we're still on login page or have moved to authenticated area
            if self.login_manager.is_logged_in():
                self.logger.info("Session restoration successful - already logged in")
                return True
            else:
                self.logger.info("Session restoration failed - redirected to login")
                return False
                
        except Exception as e:
            self.logger.warning(f"Session restoration failed: {str(e)}")
            return False
    
    def _perform_login(self):
        """Perform the complete login flow."""
        try:
            self.logger.info("Starting login flow...")
            
            # Step 1: Navigate to initial page
            self.browser_manager.navigate_to(self.config.EFPS_URL)
            time.sleep(2)  # Brief pause for page stability
            
            # Step 2: Click initial login button
            if not self._click_initial_login():
                return False
            
            # Step 3: Perform SSO login
            login_success = self.login_manager.perform_login()
            if not login_success:
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Login flow failed: {str(e)}")
            save_screenshot(self.browser_manager.driver, self.artifacts_dir, "error_login_flow")
            return False
    
    def _click_initial_login(self):
        """Click the initial login button on the main page."""
        try:
            self.logger.info("Clicking initial login button...")
            
            # Find and click the initial login button
            initial_login_btn = self.browser_manager.wait_for_clickable(
                self.config.INITIAL_LOGIN_BTN,
                timeout=10
            )
            
            if not initial_login_btn:
                self.logger.warning("Initial login button not found, may already be on login page")
                # Check if we're already on login page by looking for login form
                sso_field = self.browser_manager.driver.find_elements(By.CSS_SELECTOR, self.config.SSO_LOGIN_SELECTOR)
                if sso_field:
                    self.logger.info("Already on login page - proceeding with SSO login")
                    return True
                else:
                    self.logger.error("Could not find login button and not on login page")
                    return False
            
            # Click the button
            initial_login_btn.click()
            self.logger.info("Initial login button clicked")
            
            # Wait for page to load
            time.sleep(3)
            
            save_screenshot(self.browser_manager.driver, self.artifacts_dir, "01_initial_login_clicked")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to click initial login button: {str(e)}")
            return False
    
    def _handle_fpsuid_auth(self):
        """Handle FPSUID authentication if present."""
        try:
            self.logger.info("Checking for FPSUID authentication...")

            # Check if FPSUID field is present
            fpsuid_field = self.browser_manager.driver.find_elements(By.CSS_SELECTOR, self.config.FPSUID_SELECTOR)
            if not fpsuid_field:
                self.logger.info("FPSUID field not found, proceeding to next step")
                return True

            self.logger.info("FPSUID field found, handling authentication...")

            # Enter FPSUID (this would need to be configured)
            fpsuid_value = self.config.FPSUID  # From environment variable
            fpsuid_field[0].clear()
            fpsuid_field[0].send_keys(fpsuid_value)
            self.logger.info(f"Entered FPSUID: {fpsuid_value}")

            # Click authentication button
            auth_button = self.browser_manager.wait_for_clickable(self.config.AUTHENTICATION_BTN, timeout=10)
            if auth_button:
                auth_button.click()
                self.logger.info("Clicked authentication button")
                time.sleep(3)  # Wait for processing

                save_screenshot(self.browser_manager.driver, self.artifacts_dir, "07_fpsuid_auth_completed")
                return True
            else:
                self.logger.error("Authentication button not found")
                return False

        except Exception as e:
            self.logger.error(f"FPSUID authentication failed: {str(e)}")
            save_screenshot(self.browser_manager.driver, self.artifacts_dir, "error_fpsuid")
            return False

    def _handle_auth_type_selection(self):
        """Handle authentication type selection and login."""
        try:
            self.logger.info("Handling authentication type selection...")

            # Check if authentication type dropdown exists
            auth_dropdown = self.browser_manager.driver.find_elements(By.CSS_SELECTOR, self.config.AUTH_DROPDOWN)
            if not auth_dropdown:
                self.logger.info("Authentication type dropdown not found on current page")
                return True

            # Select Biometric authentication
            from selenium.webdriver.support.ui import Select
            select = Select(auth_dropdown[0])

            try:
                select.select_by_value("1")  # Biometric has value="1"
                self.logger.info("Selected Biometric authentication type")

                # Brief pause for selection to register
                time.sleep(2)

                # Find and click the Login button
                login_button = self.browser_manager.driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
                login_button.click()
                self.logger.info("Clicked Login button after authentication type selection")

                # Wait for page transition
                time.sleep(5)

                save_screenshot(self.browser_manager.driver, self.artifacts_dir, "08_auth_type_selected_and_login")
                return True

            except Exception as e:
                self.logger.error(f"Failed to select authentication type or click login: {str(e)}")
                return False

        except Exception as e:
            self.logger.error(f"Authentication type selection failed: {str(e)}")
            save_screenshot(self.browser_manager.driver, self.artifacts_dir, "error_auth_type_selection")
            return False

    def _handle_biometric_auth(self):
        """Handle biometric authentication flow."""
        try:
            self.logger.info("Starting biometric authentication...")

            # Handle device selection
            if not self.device_handler.handle_device_selection():
                return False

            # Handle biometric capture
            if not self.device_handler.capture_biometric():
                return False

            return True

        except Exception as e:
            self.logger.error(f"Biometric authentication failed: {str(e)}")
            save_screenshot(self.browser_manager.driver, self.artifacts_dir, "error_biometric")
            return False
    
    def _save_session(self):
        """Save current session cookies for future use."""
        try:
            self.logger.info("Saving session cookies...")
            self.browser_manager.save_cookies()
            self.logger.info("Session cookies saved successfully")
        except Exception as e:
            self.logger.warning(f"Failed to save session cookies: {str(e)}")
    
    def _navigate_post_login(self):
        """Navigate to the main post-login areas."""
        try:
            self.logger.info("Starting post-login navigation...")
            
            # Perform post-login navigation
            success = self.post_login_manager.navigate_post_login()
            
            if success:
                # Take final screenshots for verification
                save_screenshot(
                    self.browser_manager.driver, 
                    self.artifacts_dir, 
                    "03_final_success"
                )
                save_page_source(
                    self.browser_manager.driver, 
                    self.artifacts_dir, 
                    "final_page_source.html"
                )
                
                self.logger.info("Post-login navigation completed successfully")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Post-login navigation failed: {str(e)}")
            save_screenshot(self.browser_manager.driver, self.artifacts_dir, "error_post_login")
            return False
    
    def cleanup(self):
        """Clean up resources and close browser."""
        try:
            self.logger.info("Cleaning up resources...")
            if hasattr(self, 'browser_manager'):
                self.browser_manager.close()
            self.logger.info("Cleanup completed")
        except Exception as e:
            self.logger.warning(f"Error during cleanup: {str(e)}")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()