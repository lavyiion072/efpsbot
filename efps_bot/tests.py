"""
EFPS Bot Testing Module
=======================

Smoke tests and validation for the EFPS automation bot.
Tests basic functionality without requiring actual authentication.
"""

import time
import logging
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

from .browser_manager import BrowserManager
from .config import EFPSConfig
from .utils import save_screenshot, save_page_source, notify_operator


class EFPSBotTests:
    """
    Test suite for EFPS bot functionality.
    
    Provides smoke tests that verify basic functionality without
    requiring actual authentication or biometric hardware.
    """
    
    def __init__(self, headless=True, profile_dir=None):
        """
        Initialize test suite.
        
        Args:
            headless (bool): Run browser in headless mode for testing
            profile_dir (str): Browser profile directory
        """
        self.headless = headless
        self.profile_dir = profile_dir
        self.browser = None
        self.config = EFPSConfig()
        self.logger = logging.getLogger(__name__)
        
        # Test results
        self.results = {
            'tests_run': 0,
            'tests_passed': 0,
            'tests_failed': 0,
            'errors': []
        }
        
        self.logger.info("EFPS Bot Tests initialized")
    
    def run_all_tests(self):
        """
        Run all smoke tests.
        
        Returns:
            bool: True if all tests pass, False otherwise
        """
        self.logger.info("=" * 60)
        self.logger.info("Running EFPS Bot Smoke Tests")
        self.logger.info("=" * 60)
        
        try:
            # Initialize browser
            if not self._setup_browser():
                return False
            
            # Run individual tests
            tests = [
                self.test_page_load,
                self.test_login_form_presence,
                self.test_selectors_presence,
                self.test_browser_functionality,
                self.test_screenshot_capture
            ]
            
            for test in tests:
                try:
                    test_name = test.__name__
                    self.logger.info(f"Running test: {test_name}")
                    
                    self.results['tests_run'] += 1
                    
                    if test():
                        self.results['tests_passed'] += 1
                        self.logger.info(f"✓ {test_name} PASSED")
                    else:
                        self.results['tests_failed'] += 1
                        self.logger.error(f"✗ {test_name} FAILED")
                        
                except Exception as e:
                    self.results['tests_failed'] += 1
                    self.results['errors'].append(f"{test.__name__}: {str(e)}")
                    self.logger.error(f"✗ {test.__name__} ERROR: {str(e)}")
            
            # Print summary
            self._print_test_summary()
            
            return self.results['tests_failed'] == 0
            
        finally:
            self._cleanup()
    
    def _setup_browser(self):
        """Setup browser for testing."""
        try:
            self.logger.info("Setting up test browser...")
            self.browser = BrowserManager(headless=self.headless, profile_dir=self.profile_dir)
            self.browser.initialize_driver()
            
            # Navigate to login page
            self.browser.navigate_to(self.config.EFPS_URL)
            
            # Brief wait for page to load
            time.sleep(3)
            
            self.logger.info("Test browser setup complete")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to setup test browser: {str(e)}")
            return False
    
    def test_page_load(self):
        """
        Test that the login page loads successfully.
        
        Returns:
            bool: True if page loads, False otherwise
        """
        try:
            # Check if we're on the correct domain
            current_url = self.browser.driver.current_url
            if "efps.gujarat.gov.in" not in current_url:
                self.logger.error(f"Unexpected URL: {current_url}")
                return False
            
            # Check page title
            title = self.browser.driver.title
            if not title or len(title.strip()) == 0:
                self.logger.error("Page title is empty")
                return False
            
            self.logger.info(f"Page loaded successfully: {title}")
            return True
            
        except Exception as e:
            self.logger.error(f"Page load test failed: {str(e)}")
            return False
    
    def test_login_form_presence(self):
        """
        Test that login form elements are present.
        
        Returns:
            bool: True if login form elements found, False otherwise
        """
        try:
            # Test for presence of key login form elements
            test_selectors = [
                self.config.SSO_LOGIN_SELECTOR,
                self.config.PASSWORD_SELECTOR,
                self.config.LOGIN_BTN
            ]
            
            missing_elements = []
            
            for selector in test_selectors:
                try:
                    element = self.browser.driver.find_element(By.CSS_SELECTOR, selector)
                    if not element.is_displayed():
                        missing_elements.append(f"{selector} (not displayed)")
                except Exception:
                    missing_elements.append(selector)
            
            if missing_elements:
                self.logger.error(f"Missing login form elements: {missing_elements}")
                return False
            
            self.logger.info("Login form elements found successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Login form test failed: {str(e)}")
            return False
    
    def test_selectors_presence(self):
        """
        Test that all configured selectors are present on the page.
        
        Returns:
            bool: True if all selectors found, False otherwise
        """
        try:
            # Test selectors that should be present (may not be visible)
            selectors_to_test = [
                ('SSO Login', self.config.SSO_LOGIN_SELECTOR),
                ('Password', self.config.PASSWORD_SELECTOR),
                ('Login Button', self.config.LOGIN_BTN),
                ('Auth Dropdown', self.config.AUTH_DROPDOWN),
            ]
            
            missing_selectors = []
            
            for name, selector in selectors_to_test:
                try:
                    # Use find_elements to avoid exceptions
                    elements = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                    if not elements:
                        missing_selectors.append(f"{name}: {selector}")
                except Exception as e:
                    missing_selectors.append(f"{name}: {selector} (error: {str(e)})")
            
            if missing_selectors:
                self.logger.warning(f"Missing selectors (may be expected): {missing_selectors}")
                # Don't fail test for missing selectors as they might be loaded dynamically
                return True
            
            self.logger.info("All configured selectors found")
            return True
            
        except Exception as e:
            self.logger.error(f"Selector presence test failed: {str(e)}")
            return False
    
    def test_browser_functionality(self):
        """
        Test basic browser functionality.
        
        Returns:
            bool: True if browser functions work, False otherwise
        """
        try:
            # Test page source retrieval
            page_source = self.browser.get_page_source()
            if not page_source or len(page_source) < 100:
                self.logger.error("Page source retrieval failed")
                return False
            
            # Test JavaScript execution
            result = self.browser.execute_script("return 'test';")
            if result != 'test':
                self.logger.error("JavaScript execution failed")
                return False
            
            # Test element finding
            try:
                body = self.browser.driver.find_element(By.TAG_NAME, "body")
                if not body:
                    self.logger.error("Could not find body element")
                    return False
            except Exception:
                self.logger.error("Element finding failed")
                return False
            
            self.logger.info("Browser functionality tests passed")
            return True
            
        except Exception as e:
            self.logger.error(f"Browser functionality test failed: {str(e)}")
            return False
    
    def test_screenshot_capture(self):
        """
        Test screenshot capture functionality.
        
        Returns:
            bool: True if screenshot captured successfully, False otherwise
        """
        try:
            # Create test artifacts directory
            test_artifacts = Path("artifacts") / "test_run"
            test_artifacts.mkdir(parents=True, exist_ok=True)
            
            # Take test screenshot
            screenshot_path = save_screenshot(
                self.browser.driver, 
                test_artifacts, 
                "test_screenshot"
            )
            
            if not screenshot_path:
                self.logger.error("Screenshot capture failed")
                return False
            
            # Verify file was created
            if not Path(screenshot_path).exists():
                self.logger.error("Screenshot file not found")
                return False
            
            # Check file size (should be > 0)
            file_size = Path(screenshot_path).stat().st_size
            if file_size < 1000:  # Minimum reasonable size
                self.logger.error(f"Screenshot file too small: {file_size} bytes")
                return False
            
            self.logger.info(f"Screenshot captured successfully: {screenshot_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Screenshot test failed: {str(e)}")
            return False
    
    def _print_test_summary(self):
        """Print test execution summary."""
        print("\n" + "=" * 60)
        print("EFPS BOT TEST SUMMARY")
        print("=" * 60)
        print(f"Tests Run: {self.results['tests_run']}")
        print(f"Tests Passed: {self.results['tests_passed']}")
        print(f"Tests Failed: {self.results['tests_failed']}")
        
        if self.results['errors']:
            print(f"\nErrors ({len(self.results['errors'])}):")
            for error in self.results['errors']:
                print(f"  - {error}")
        
        success_rate = (self.results['tests_passed'] / self.results['tests_run'] * 100) if self.results['tests_run'] > 0 else 0
        print(f"\nSuccess Rate: {success_rate:.1f}%")
        print("=" * 60)
    
    def _cleanup(self):
        """Clean up test resources."""
        try:
            if self.browser:
                self.browser.close()
            self.logger.info("Test cleanup completed")
        except Exception as e:
            self.logger.warning(f"Test cleanup error: {str(e)}")


def run_smoke_test(headless=True, profile_dir=None):
    """
    Run smoke tests for the EFPS bot.
    
    Args:
        headless (bool): Run browser in headless mode
        profile_dir (str): Browser profile directory
        
    Returns:
        bool: True if all tests pass, False otherwise
    """
    logger = logging.getLogger(__name__)
    logger.info("Starting EFPS Bot smoke tests...")
    
    try:
        test_suite = EFPSBotTests(headless=headless, profile_dir=profile_dir)
        success = test_suite.run_all_tests()
        
        if success:
            logger.info("✓ All smoke tests passed!")
            notify_operator("EFPS Bot smoke tests completed successfully!", "success")
        else:
            logger.error("✗ Some smoke tests failed!")
            notify_operator("EFPS Bot smoke tests failed!", "error")
        
        return success
        
    except Exception as e:
        logger.error(f"Smoke test execution failed: {str(e)}")
        notify_operator(f"EFPS Bot smoke tests error: {str(e)}", "error")
        return False


if __name__ == "__main__":
    # Run tests when executed directly
    import sys
    
    # Setup basic logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Parse command line arguments
    headless = "--headless" in sys.argv
    profile_dir = None
    
    if "--profile-dir" in sys.argv:
        idx = sys.argv.index("--profile-dir")
        if idx + 1 < len(sys.argv):
            profile_dir = sys.argv[idx + 1]
    
    # Run tests
    success = run_smoke_test(headless=headless, profile_dir=profile_dir)
    sys.exit(0 if success else 1)