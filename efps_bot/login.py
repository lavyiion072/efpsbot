"""
EFPS Bot Login Manager
======================

Handles the complete login flow including username/password entry,
CAPTCHA handling, authentication type selection, and biometric setup.
"""

import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from .utils import wait_for_user_input, save_screenshot, notify_operator


class LoginManager:
    """
    Manages the complete login flow for EFPS portal.
    
    This class handles:
    - Username/password entry
    - CAPTCHA detection and operator prompts
    - Authentication type selection (Biometric)
    - Login button interaction
    - Login state validation
    """
    
    def __init__(self, browser_manager, config):
        """
        Initialize Login Manager.
        
        Args:
            browser_manager: BrowserManager instance
            config: EFPSConfig instance
        """
        self.browser = browser_manager
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Retry configuration
        self.max_retries = config.RETRY_ATTEMPTS
        self.login_success = False
        
        self.logger.info("LoginManager initialized")
    
    def perform_login(self):
        """
        Execute the complete login flow.
        
        Returns:
            bool: True if login successful, False otherwise
        """
        try:
            self.logger.info("=" * 50)
            self.logger.info("Starting EFPS Login Flow")
            self.logger.info("=" * 50)
            
            # Step 1: Fill credentials
            if not self._fill_credentials():
                return False
            
            # Step 2: Handle CAPTCHA if present
            if not self._handle_captcha():
                return False
            
            # Step 3: Click login button
            if not self._click_login():
                return False
            
            # Step 4: Wait for login completion and validate
            if not self._validate_login():
                return False
            
            self.logger.info("Login flow completed successfully!")
            return True
            
        except Exception as e:
            self.logger.error(f"Login flow failed: {str(e)}")
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "error_login_flow")
            return False
    
    def _fill_credentials(self):
        """Fill username and password fields."""
        try:
            self.logger.info("Filling login credentials...")
            
            # First verify we're on the correct login page
            if not self._verify_login_page():
                self.logger.error("Not on correct login page - cannot fill credentials")
                return False
            
            # Find and fill username field
            username_field = self._find_login_element(
                self.config.SSO_LOGIN_SELECTOR,
                "SSO Login ID field",
                self.config.ELEMENT_TIMEOUT
            )
            
            if not username_field:
                self.logger.error("Could not find username field")
                return False
            
            # Clear and enter username
            username_field.clear()
            username_field.send_keys(self.config.EFPS_USER)
            self.logger.info(f"Username entered: {self.config.EFPS_USER}")
            
            # Find and fill password field
            password_field = self._find_login_element(
                self.config.PASSWORD_SELECTOR,
                "Password field",
                self.config.ELEMENT_TIMEOUT
            )
            
            if not password_field:
                self.logger.error("Could not find password field")
                return False
            
            # Clear and enter password
            password_field.clear()
            password_field.send_keys(self.config.EFPS_PASS)
            self.logger.info("Password entered")
            
            # Take screenshot after credentials entered
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "03_credentials_entered")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to fill credentials: {str(e)}")
            return False
    
    def _verify_login_page(self):
        """Verify we're on the correct login page with SSO form."""
        try:
            # Check for key elements that indicate we're on the SSO login page
            sso_field = self.browser.driver.find_elements(By.CSS_SELECTOR, self.config.SSO_LOGIN_SELECTOR)
            password_field = self.browser.driver.find_elements(By.CSS_SELECTOR, self.config.PASSWORD_SELECTOR)
            
            if sso_field and password_field:
                self.logger.info("Verified - on SSO login page")
                return True
            else:
                self.logger.warning("Not on SSO login page - SSO fields not found")
                return False
                
        except Exception as e:
            self.logger.error(f"Error verifying login page: {str(e)}")
            return False
    
    def _handle_captcha(self):
        """Detect and handle CAPTCHA input."""
        try:
            self.logger.info("Checking for CAPTCHA...")
            
            # Check if CAPTCHA is present
            captcha_element = self._find_login_element(
                self.config.CAPTCHA_SELECTOR,
                "CAPTCHA field",
                timeout=5  # Quick check, CAPTCHA might not always be present
            )
            
            if not captcha_element:
                self.logger.info("No CAPTCHA detected, proceeding...")
                return True
            
            # CAPTCHA is present, need operator intervention
            self.logger.warning("CAPTCHA detected - operator intervention required")
            notify_operator("CAPTCHA detected. Please solve the CAPTCHA in the browser.", "warning")
            
            # Prompt operator to solve CAPTCHA
            wait_for_user_input(
                "Please solve the CAPTCHA in the browser and press Enter when done...",
                timeout=None  # No timeout, wait for user
            )
            
            # Verify CAPTCHA was solved (optional check)
            time.sleep(2)
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "04_captcha_completed")
            
            self.logger.info("CAPTCHA handling completed")
            return True
            
        except Exception as e:
            self.logger.error(f"CAPTCHA handling failed: {str(e)}")
            return False
    
    # Authentication type selection is now handled in the main automation flow
    # after FPSUID authentication, not in the login module
    
    def _click_login(self):
        """Click the login button."""
        try:
            self.logger.info("Clicking login button...")
            
            # Find login button
            login_button = self._find_login_element(
                self.config.LOGIN_BTN,
                "Login button",
                self.config.ELEMENT_TIMEOUT
            )
            
            if not login_button:
                self.logger.error("Could not find login button")
                return False
            
            # Ensure button is clickable
            wait_for_element_clickable(login_button, self.config.ELEMENT_TIMEOUT)
            
            # Click the button
            login_button.click()
            self.logger.info("Login button clicked")
            
            # Wait for page to process login
            time.sleep(5)  # Give time for login processing
            
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "05_login_clicked")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to click login button: {str(e)}")
            return False
    
    def _validate_login(self):
        """Validate that login was successful."""
        try:
            self.logger.info("Validating login success...")

            # Wait for either success indicators or redirection
            start_time = time.time()
            timeout = 30  # 30 seconds timeout for login validation

            while time.time() - start_time < timeout:
                # Check current URL for redirects
                current_url = self.browser.driver.current_url

                # Check for login failure indicators
                if self._detect_login_failure():
                    self.logger.error("Login failure detected")
                    return False

                # Check for success indicators
                if self.is_logged_in():
                    self.logger.info("Login validation successful!")
                    self.login_success = True
                    return True

                # Check for FPSUID field (indicates successful login but needs additional auth)
                if self._check_for_fpsuid_field():
                    self.logger.info("Login successful - FPSUID field detected")
                    self.login_success = True
                    return True

                # Check for biometric device selection page
                if "rdservice" in current_url or "biometric" in current_url:
                    self.logger.info("Redirected to biometric selection - login likely successful")
                    self.login_success = True
                    return True

                time.sleep(2)

            # Check one more time at the end
            if self.is_logged_in() or self._check_for_fpsuid_field():
                self.logger.info("Login validation successful (final check)!")
                return True

            self.logger.warning("Login validation timeout - checking page state")

            # Take screenshot for debugging
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "06_login_validation_timeout")

            # Check if we're still on login page
            if "login" in self.browser.driver.current_url.lower():
                self.logger.error("Still on login page - login likely failed")
                return False

            # Assume success if we're not obviously failed
            self.logger.info("Assuming login success based on page state")
            return True

        except Exception as e:
            self.logger.error(f"Login validation failed: {str(e)}")
            return False

    def _check_for_fpsuid_field(self):
        """Check if FPSUID field is present (indicates successful login)."""
        try:
            fpsuid_field = self.browser.driver.find_elements(By.CSS_SELECTOR, self.config.FPSUID_SELECTOR)
            if fpsuid_field:
                self.logger.info("FPSUID field detected - login successful")
                return True
            return False
        except Exception:
            return False
    
    def _find_login_element(self, selector, element_name, timeout=20):
        """
        Find a login form element with proper error handling.
        
        Args:
            selector (str): Element selector
            element_name (str): Descriptive name for logging
            timeout (int): Wait timeout in seconds
            
        Returns:
            WebElement or None: Found element or None if not found
        """
        try:
            element = self.browser.wait_for_element(selector, timeout)
            if element:
                self.logger.debug(f"Found {element_name}: {selector}")
                return element
            else:
                self.logger.warning(f"Could not find {element_name}: {selector}")
                return None
                
        except Exception as e:
            self.logger.warning(f"Error finding {element_name}: {str(e)}")
            return None
    
    def _detect_login_failure(self):
        """Detect if login has failed."""
        try:
            # Check for common error messages
            error_indicators = [
                "invalid credentials",
                "login failed",
                "authentication failed",
                "access denied",
                "wrong username",
                "wrong password"
            ]
            
            page_source = self.browser.get_page_source().lower()
            
            for indicator in error_indicators:
                if indicator in page_source:
                    self.logger.error(f"Login failure detected: {indicator}")
                    return True
            
            return False
            
        except Exception:
            return False
    
    def is_logged_in(self):
        """
        Check if user is currently logged in.
        
        Returns:
            bool: True if logged in, False otherwise
        """
        try:
            # Check for various logged-in indicators
            for indicator in self.config.LOGGED_IN_INDICATORS:
                try:
                    element = self.browser.driver.find_element(By.CSS_SELECTOR, indicator)
                    if element and element.is_displayed():
                        return True
                except NoSuchElementException:
                    continue
            
            # Check URL patterns that indicate successful login
            current_url = self.browser.driver.current_url.lower()
            login_success_patterns = [
                "dashboard",
                "home",
                "profile",
                "rdservice",
                "biometric"
            ]
            
            for pattern in login_success_patterns:
                if pattern in current_url:
                    return True
            
            return False
            
        except Exception as e:
            self.logger.debug(f"Error checking login status: {str(e)}")
            return False


def wait_for_element_clickable(element, timeout=20):
    """Wait for element to be clickable."""
    try:
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        
        WebDriverWait(element.parent, timeout).until(
            EC.element_to_be_clickable(element)
        )
        return True
    except Exception:
        return False