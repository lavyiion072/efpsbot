"""
EFPS Bot Post-Login Navigation Manager
======================================

Handles navigation and interactions after successful biometric authentication.
Manages the final steps of the automation including service navigation and file access.
"""

import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from .utils import wait_for_user_input, save_screenshot, notify_operator


class PostLoginManager:
    """
    Manages post-login navigation and interactions.
    
    This class handles:
    - Clicking RD Service links if present
    - Navigating to Home after authentication
    - Closing instruction modals/pop-ups
    - Opening header File menu
    - Taking final verification screenshots
    """
    
    def __init__(self, browser_manager, config):
        """
        Initialize Post-Login Manager.
        
        Args:
            browser_manager: BrowserManager instance
            config: EFPSConfig instance
        """
        self.browser = browser_manager
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        self.logger.info("PostLoginManager initialized")
    
    def navigate_post_login(self):
        """
        Execute the complete post-login navigation flow.
        
        Returns:
            bool: True if navigation completed successfully
        """
        try:
            self.logger.info("=" * 50)
            self.logger.info("Starting Post-Login Navigation")
            self.logger.info("=" * 50)
            
            # Step 1: Look for and click RD Service link
            if not self._navigate_rdservice():
                self.logger.warning("RD Service navigation skipped or failed")
            
            # Step 2: Navigate to Home
            if not self._navigate_to_home():
                return False
            
            # Step 3: Close instruction modal/pop-up
            if not self._close_instruction_modal():
                self.logger.warning("Could not close instruction modal")
            
            # Step 4: Open File menu
            if not self._open_file_menu():
                return False
            
            # Step 5: Take final verification
            self._final_verification()
            
            self.logger.info("Post-login navigation completed successfully!")
            return True
            
        except Exception as e:
            self.logger.error(f"Post-login navigation failed: {str(e)}")
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "error_post_login_navigation")
            return False
    
    def _navigate_rdservice(self):
        """Navigate to RD Service if link is present."""
        try:
            self.logger.info("Looking for RD Service link...")
            
            # Try to find and click RD Service link
            rdservice_link = self._find_rdservice_link()
            
            if rdservice_link:
                self.logger.info("Found RD Service link, clicking...")
                rdservice_link.click()
                
                # Wait for page to load
                time.sleep(3)
                
                save_screenshot(self.browser.driver, self.browser.artifacts_dir, "14_rdservice_clicked")
                self.logger.info("RD Service link clicked successfully")
                return True
            else:
                self.logger.info("RD Service link not found, proceeding to Home")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to navigate RD Service: {str(e)}")
            return False
    
    def _find_rdservice_link(self):
        """Find the RD Service link on the page."""
        try:
            # Try multiple selectors for RD Service link
            rdservice_selectors = [
                self.config.RDSERVICE_LINK,
                'a[href*="rdservice"]',
                'a[href*="rd-service"]',
                'a[href*="rdservices"]',
                'a[class*="rdservice"]',
                'a:contains("RD Service")',
                'a:contains("rdservice")',
                '.rdservice-link',
                '#rdserviceLink'
            ]
            
            for selector in rdservice_selectors:
                try:
                    # Handle :contains selectors that aren't standard CSS
                    if ":contains(" in selector:
                        # Use JavaScript to find elements with specific text
                        link = self._find_element_by_text(selector)
                        if link:
                            self.logger.debug(f"Found RD Service link by text: {selector}")
                            return link
                    else:
                        link = self.browser.driver.find_element(By.CSS_SELECTOR, selector)
                        if link and link.is_displayed():
                            self.logger.debug(f"Found RD Service link: {selector}")
                            return link
                except NoSuchElementException:
                    continue
                except Exception as e:
                    self.logger.debug(f"Error with RD Service selector {selector}: {str(e)}")
                    continue
            
            self.logger.warning("RD Service link not found with any selector")
            return None
            
        except Exception as e:
            self.logger.error(f"Error finding RD Service link: {str(e)}")
            return None
    
    def _find_element_by_text(self, selector):
        """Find element by text content using JavaScript."""
        try:
            # Extract text from selector like "a:contains('RD Service')"
            if ":contains(" in selector:
                parts = selector.split(":contains(")
                if len(parts) == 2:
                    tag = parts[0].strip()
                    text = parts[1].rstrip("')").strip("'\"")
                    
                    # Use JavaScript to find elements with specific text
                    script = f"""
                    var elements = document.querySelectorAll('{tag}');
                    for (var i = 0; i < elements.length; i++) {{
                        if (elements[i].textContent.includes('{text}')) {{
                            return elements[i];
                        }}
                    }}
                    return null;
                    """
                    
                    element = self.browser.driver.execute_script(script)
                    return element
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Error finding element by text: {str(e)}")
            return None
    
    def _navigate_to_home(self):
        """Navigate to Home page or button."""
        try:
            self.logger.info("Looking for Go to Home button...")
            
            # Try to find and click Go to Home button
            home_button = self._find_home_button()
            
            if home_button:
                self.logger.info("Found Go to Home button, clicking...")
                
                # Ensure button is clickable
                if not self._wait_for_button_clickable(home_button):
                    self.logger.warning("Home button is not clickable")
                    return False
                
                home_button.click()
                
                # Wait for page to load
                time.sleep(5)
                
                # Wait for network to be idle
                self._wait_for_network_idle()
                
                save_screenshot(self.browser.driver, self.browser.artifacts_dir, "15_home_clicked")
                self.logger.info("Go to Home clicked successfully")
                return True
            else:
                self.logger.warning("Go to Home button not found, might already be on home page")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to navigate to Home: {str(e)}")
            return False
    
    def _find_home_button(self):
        """Find the Go to Home button."""
        try:
            # Try multiple selectors for Home button
            home_selectors = [
                self.config.GO_HOME_BTN,
                'button:contains("Go to Home")',
                'button:contains("go to home")',
                'button:contains("Home")',
                'a:contains("Go to Home")',
                'a:contains("Home")',
                'button[id*="home"]',
                'button[class*="home"]',
                '.home-button',
                '#goHome',
                '#homeButton',
                'input[value*="Home"]',
                'input[value*="home"]'
            ]
            
            for selector in home_selectors:
                try:
                    # Handle :contains selectors
                    if ":contains(" in selector:
                        button = self._find_element_by_text(selector)
                        if button and button.is_displayed():
                            self.logger.debug(f"Found Home button by text: {selector}")
                            return button
                    else:
                        button = self.browser.driver.find_element(By.CSS_SELECTOR, selector)
                        if button and button.is_displayed():
                            self.logger.debug(f"Found Home button: {selector}")
                            return button
                except NoSuchElementException:
                    continue
                except Exception as e:
                    self.logger.debug(f"Error with Home selector {selector}: {str(e)}")
                    continue
            
            self.logger.warning("Home button not found with any selector")
            return None
            
        except Exception as e:
            self.logger.error(f"Error finding Home button: {str(e)}")
            return None
    
    def _wait_for_button_clickable(self, button, timeout=10):
        """Wait for button to be clickable."""
        try:
            WebDriverWait(self.browser.driver, timeout).until(
                EC.element_to_be_clickable(button)
            )
            return True
        except TimeoutException:
            return False
    
    def _wait_for_network_idle(self, timeout=30):
        """Wait for network to be idle after navigation."""
        try:
            # JavaScript to check if network is idle
            script = """
            return new Promise((resolve) => {
                if (document.readyState === 'complete') {
                    resolve(true);
                } else {
                    setTimeout(() => resolve(true), 5000);
                }
            });
            """
            
            self.browser.driver.execute_script(script)
            self.logger.debug("Network idle check completed")
            
        except Exception as e:
            self.logger.debug(f"Network idle check failed: {str(e)}")
    
    def _close_instruction_modal(self):
        """Close instruction modal/pop-up if present."""
        try:
            self.logger.info("Checking for instruction modal/pop-up...")
            
            # Try multiple approaches to close modal
            modal_closed = False
            
            # Approach 1: Find close button
            close_button = self._find_modal_close_button()
            if close_button:
                self.logger.info("Found modal close button, clicking...")
                close_button.click()
                modal_closed = True
            
            # Approach 2: Press Escape key
            if not modal_closed:
                from selenium.webdriver.common.keys import Keys
                self.browser.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                self.logger.info("Pressed Escape key to close modal")
                modal_closed = True
            
            # Approach 3: Click outside modal (if we can detect it)
            if not modal_closed:
                modal_closed = self._click_outside_modal()
            
            if modal_closed:
                time.sleep(2)  # Brief pause for modal to close
                save_screenshot(self.browser.driver, self.browser.artifacts_dir, "16_modal_closed")
                self.logger.info("Instruction modal closed successfully")
                return True
            else:
                self.logger.warning("Could not close instruction modal")
                return False
                
        except Exception as e:
            self.logger.warning(f"Error closing instruction modal: {str(e)}")
            return False
    
    def _find_modal_close_button(self):
        """Find modal close button using various selectors."""
        try:
            # Try multiple selectors for close button
            close_selectors = [
                self.config.MODAL_CLOSE,
                'button[aria-label="Close"]',
                'button[aria-label="close"]',
                '.modal .close',
                '.modal-close',
                '.close-btn',
                'button.close',
                'a.close',
                '.modal-header .close',
                '.popup-close',
                '[data-dismiss="modal"]',
                '.fa-times',
                '.icon-close'
            ]
            
            for selector in close_selectors:
                try:
                    close_button = self.browser.driver.find_element(By.CSS_SELECTOR, selector)
                    if close_button and close_button.is_displayed():
                        self.logger.debug(f"Found modal close button: {selector}")
                        return close_button
                except NoSuchElementException:
                    continue
                except Exception as e:
                    self.logger.debug(f"Error with close selector {selector}: {str(e)}")
                    continue
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Error finding modal close button: {str(e)}")
            return None
    
    def _click_outside_modal(self):
        """Try to click outside modal to close it."""
        try:
            # JavaScript to click outside modal
            script = """
            var modals = document.querySelectorAll('.modal, .popup, .overlay');
            if (modals.length > 0) {
                var modal = modals[modals.length - 1]; // Get last modal
                modal.click();
                return true;
            }
            return false;
            """
            
            result = self.browser.driver.execute_script(script)
            return result
            
        except Exception as e:
            self.logger.debug(f"Error clicking outside modal: {str(e)}")
            return False
    
    def _open_file_menu(self):
        """Open the File menu in the header."""
        try:
            self.logger.info("Opening File menu...")
            
            # Find and click File menu
            file_menu = self._find_file_menu()
            
            if file_menu:
                self.logger.info("Found File menu, clicking...")
                
                # Ensure menu is clickable
                if not self._wait_for_element_clickable(file_menu):
                    self.logger.warning("File menu is not clickable")
                    return False
                
                file_menu.click()
                
                # Wait for menu to open
                time.sleep(2)
                
                save_screenshot(self.browser.driver, self.browser.artifacts_dir, "17_file_menu_opened")
                self.logger.info("File menu opened successfully")
                return True
            else:
                self.logger.warning("File menu not found automatically")
                return self._prompt_manual_file_menu()
                
        except Exception as e:
            self.logger.error(f"Failed to open File menu: {str(e)}")
            return False
    
    def _find_file_menu(self):
        """Find the File menu in the header."""
        try:
            # Try multiple selectors for File menu
            file_selectors = [
                self.config.HEADER_FILE,
                'header a:contains("File")',
                'nav a:contains("File")',
                '.header a:contains("File")',
                'a:contains("File")',
                '.menu a:contains("File")',
                'header nav a',
                '.file-menu',
                '#fileMenu',
                '[data-menu="file"]'
            ]
            
            for selector in file_selectors:
                try:
                    # Handle :contains selectors
                    if ":contains(" in selector:
                        menu = self._find_element_by_text(selector)
                        if menu and menu.is_displayed():
                            self.logger.debug(f"Found File menu by text: {selector}")
                            return menu
                    else:
                        # Look for all links and check if any contains "File"
                        links = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                        for link in links:
                            if "File" in link.text and link.is_displayed():
                                self.logger.debug(f"Found File menu: {selector}")
                                return link
                except Exception as e:
                    self.logger.debug(f"Error with File menu selector {selector}: {str(e)}")
                    continue
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error finding File menu: {str(e)}")
            return None
    
    def _wait_for_element_clickable(self, element, timeout=10):
        """Wait for element to be clickable."""
        try:
            WebDriverWait(self.browser.driver, timeout).until(
                EC.element_to_be_clickable(element)
            )
            return True
        except TimeoutException:
            return False
    
    def _prompt_manual_file_menu(self):
        """Prompt user to manually click File menu."""
        try:
            self.logger.warning("Manual File menu navigation required")
            notify_operator("Please click on the File menu in the browser header", "warning")
            
            # Take screenshot for user reference
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "18_manual_file_menu")
            
            # Prompt for manual action
            wait_for_user_input(
                "Please click on the File menu in the browser header and press Enter when done...",
                timeout=None
            )
            
            # Brief pause to ensure action is completed
            time.sleep(3)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Manual File menu navigation failed: {str(e)}")
            return False
    
    def _final_verification(self):
        """Perform final verification and take screenshots."""
        try:
            self.logger.info("Performing final verification...")
            
            # Take final screenshots for verification
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "19_final_verification")
            
            # Save page source for audit
            if self.config.SAVE_PAGE_SOURCE:
                from .utils import save_page_source
                save_page_source(self.browser.driver, self.browser.artifacts_dir, "final_post_login_source.html")
            
            # Log current page state
            current_url = self.browser.driver.current_url
            page_title = self.browser.driver.title
            
            self.logger.info(f"Final page URL: {current_url}")
            self.logger.info(f"Final page title: {page_title}")
            
            # Verify we're in a logged-in state
            if self._verify_logged_in_state():
                self.logger.info("Logged-in state verified successfully")
            else:
                self.logger.warning("Could not verify logged-in state")
            
            self.logger.info("Final verification completed")
            
        except Exception as e:
            self.logger.error(f"Final verification failed: {str(e)}")
    
    def _verify_logged_in_state(self):
        """Verify that user is in a logged-in state."""
        try:
            # Check for logged-in indicators
            logged_in_indicators = [
                '.dashboard',
                '.user-menu',
                '.welcome-message',
                '.logout-btn',
                '.header-nav',
                'header nav'
            ]
            
            for indicator in logged_in_indicators:
                try:
                    element = self.browser.driver.find_element(By.CSS_SELECTOR, indicator)
                    if element and element.is_displayed():
                        return True
                except NoSuchElementException:
                    continue
            
            # Check URL for logged-in patterns
            current_url = self.browser.driver.current_url.lower()
            logged_in_patterns = ['dashboard', 'home', 'profile', 'rdservice']
            
            for pattern in logged_in_patterns:
                if pattern in current_url:
                    return True
            
            return False
            
        except Exception as e:
            self.logger.debug(f"Error verifying logged-in state: {str(e)}")
            return False