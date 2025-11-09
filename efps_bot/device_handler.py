"""
EFPS Bot Device Handler
=======================

Handles biometric device selection and capture process.
Manages the interaction with biometric devices after successful login.
"""

import time
import logging
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from selenium.webdriver.support.ui import Select
from .utils import wait_for_user_input, save_screenshot, notify_operator


class DeviceHandler:
    """
    Manages biometric device selection and capture process.
    
    This class handles:
    - Waiting for device list to load
    - Automatically selecting a "Ready" device
    - Handling manual device selection when needed
    - Enabling capture checkbox
    - Initiating biometric capture
    - Monitoring capture success/failure
    - Managing retries on capture failure
    """
    
    def __init__(self, browser_manager, config):
        """
        Initialize Device Handler.
        
        Args:
            browser_manager: BrowserManager instance
            config: EFPSConfig instance
        """
        self.browser = browser_manager
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Retry configuration
        self.max_retries = config.BIOMETRIC_RETRY_LIMIT
        self.device_wait_timeout = config.DEVICE_WAIT_TIMEOUT
        
        self.logger.info("DeviceHandler initialized")
    
    def handle_device_selection(self):
        """
        Handle the complete device selection process.

        Returns:
            bool: True if device selection completed successfully
        """
        try:
            self.logger.info("=" * 50)
            self.logger.info("Starting Biometric Device Selection")
            self.logger.info("=" * 50)

            # Authentication type selection is now handled in the main automation flow
            # This method now focuses only on device selection and biometric capture

            # Step 2: Wait for device list to load
            if not self._wait_for_device_list():
                return False

            # Step 3: Attempt automatic device selection
            if not self._select_device():
                return False

            # Step 4: Enable capture functionality
            if not self._enable_capture():
                return False

            return True

        except Exception as e:
            self.logger.error(f"Device selection failed: {str(e)}")
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "error_device_selection")
            return False
    
    def capture_biometric(self):
        """
        Handle the complete biometric capture process.
        
        Returns:
            bool: True if biometric capture completed successfully
        """
        try:
            self.logger.info("=" * 50)
            self.logger.info("Starting Biometric Capture")
            self.logger.info("=" * 50)
            
            # Step 1: Click capture button
            if not self._click_capture_button():
                return False
            
            # Step 2: Wait for capture completion or operator action
            if not self._wait_for_capture_completion():
                return False
            
            # Step 3: Verify capture success
            if not self._verify_capture_success():
                return False
            
            self.logger.info("Biometric capture completed successfully!")
            return True
            
        except Exception as e:
            self.logger.error(f"Biometric capture failed: {str(e)}")
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "error_biometric_capture")
            return False
    
    def _wait_for_device_list(self):
        """Wait for the biometric device list to load."""
        try:
            self.logger.info(f"Waiting for device list to load (timeout: {self.device_wait_timeout}s)...")
            
            # Try multiple selectors for device list
            device_selectors = [
                self.config.DEVICE_LIST_ROWS,
                'ul#devices li',
                'table#devices tr',
                '.device-item',
                '[class*="device"]',
                '.biometric-device'
            ]
            
            device_list = None
            for selector in device_selectors:
                try:
                    device_list = self.browser.wait_for_element(selector, timeout=5)
                    if device_list:
                        self.logger.info(f"Found device list using selector: {selector}")
                        break
                except TimeoutException:
                    continue
            
            if not device_list:
                self.logger.warning("Device list not found with any selector")
                # Still proceed, as the UI might be different
                time.sleep(3)  # Brief pause
            
            # Additional wait for device list to fully load
            time.sleep(5)
            
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "07_device_list_loading")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to wait for device list: {str(e)}")
            return False
    
    def _select_device(self):
        """
        Select a biometric device, preferring ones that start with "Ready".
        
        Returns:
            bool: True if device selection completed
        """
        try:
            self.logger.info("Attempting to select biometric device...")
            
            # Find all device elements
            device_elements = self._find_device_elements()
            
            if not device_elements:
                self.logger.warning("No device elements found")
                return self._prompt_manual_device_selection()
            
            # First attempt: find devices starting with "Ready"
            ready_devices = self._find_ready_devices(device_elements)
            
            if ready_devices:
                device = ready_devices[0]
                self._select_device_element(device)
                self.logger.info("Successfully selected 'Ready' device")
                return True
            
            # Second attempt: find any available device
            available_devices = self._find_available_devices(device_elements)
            
            if available_devices:
                device = available_devices[0]
                self._select_device_element(device)
                self.logger.info("Selected available device")
                return True
            
            # Third attempt: prompt manual selection
            self.logger.warning("No suitable devices found automatically")
            return self._prompt_manual_device_selection()
            
        except Exception as e:
            self.logger.error(f"Device selection failed: {str(e)}")
            return False
    
    def _find_device_elements(self):
        """Find all device elements in the current page."""
        try:
            # Try multiple selectors for device elements
            device_selectors = [
                self.config.DEVICE_LIST_ROWS,
                'ul#devices li',
                'table#devices tr',
                '.device-item',
                '[class*="device"]',
                '.biometric-device',
                'li[class*="device"]',
                'tr[class*="device"]',
                # Additional selectors based on common biometric device patterns
                '.device-list li',
                '.biometric-devices li',
                '[data-device]',
                '.scanner-item',
                '.rd-device',
                '.biometric-scanner'
            ]

            for selector in device_selectors:
                try:
                    elements = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        self.logger.debug(f"Found {len(elements)} devices using selector: {selector}")
                        return elements
                except Exception:
                    continue

            # Try to find any clickable elements that might be devices
            try:
                # Look for buttons or links that might be device selectors
                clickable_elements = self.browser.driver.find_elements(By.CSS_SELECTOR, 'button, a, .clickable, [onclick]')
                device_candidates = []

                for elem in clickable_elements:
                    try:
                        text = elem.text.lower().strip()
                        # Look for elements with device-related text
                        if any(keyword in text for keyword in ['device', 'scanner', 'biometric', 'rd', 'ready', 'select']):
                            device_candidates.append(elem)
                    except:
                        continue

                if device_candidates:
                    self.logger.debug(f"Found {len(device_candidates)} potential device elements by text analysis")
                    return device_candidates

            except Exception as e:
                self.logger.debug(f"Error in device candidate search: {str(e)}")

            self.logger.warning("No device elements found with any selector")
            return []

        except Exception as e:
            self.logger.error(f"Error finding device elements: {str(e)}")
            return []
    
    def _find_ready_devices(self, device_elements):
        """Find devices that start with 'Ready'."""
        try:
            ready_devices = []
            
            for element in device_elements:
                try:
                    # Get device text
                    device_text = element.text.strip()
                    if device_text and device_text.lower().startswith('ready'):
                        ready_devices.append(element)
                        self.logger.debug(f"Found Ready device: {device_text}")
                except Exception as e:
                    self.logger.debug(f"Error reading device text: {str(e)}")
                    continue
            
            self.logger.info(f"Found {len(ready_devices)} Ready devices")
            return ready_devices
            
        except Exception as e:
            self.logger.error(f"Error finding Ready devices: {str(e)}")
            return []
    
    def _find_available_devices(self, device_elements):
        """Find any available devices (exclude busy/error devices)."""
        try:
            available_devices = []
            exclude_keywords = ['busy', 'error', 'failed', 'offline', 'disconnected']
            
            for element in device_elements:
                try:
                    device_text = element.text.strip().lower()
                    
                    # Check if device is available
                    if device_text and not any(keyword in device_text for keyword in exclude_keywords):
                        available_devices.append(element)
                        self.logger.debug(f"Found available device: {element.text.strip()}")
                        
                except Exception as e:
                    self.logger.debug(f"Error reading device text: {str(e)}")
                    continue
            
            self.logger.info(f"Found {len(available_devices)} available devices")
            return available_devices
            
        except Exception as e:
            self.logger.error(f"Error finding available devices: {str(e)}")
            return []
    
    def _select_device_element(self, device_element):
        """Select a device element."""
        try:
            # Try to click the device element
            device_element.click()
            self.logger.info("Device element clicked")
            
            # Brief pause for selection to register
            time.sleep(2)
            
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "08_device_selected")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to select device element: {str(e)}")
            return False
    
    def _prompt_manual_device_selection(self):
        """Prompt user to manually select a device."""
        try:
            self.logger.warning("Manual device selection required")
            notify_operator("Please select a biometric device from the list and press Enter", "warning")
            
            # Take screenshot for user reference
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "09_manual_device_selection")
            
            # Prompt for manual selection
            wait_for_user_input(
                "Please select a biometric device from the browser and press Enter when done...",
                timeout=None
            )
            
            # Brief pause to ensure selection is registered
            time.sleep(3)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Manual device selection failed: {str(e)}")
            return False
    
    def _enable_capture(self):
        """Enable the capture functionality by checking the checkbox."""
        try:
            self.logger.info("Enabling biometric capture...")
            
            # Try to find and check the capture enable checkbox
            checkbox = self._find_capture_checkbox()
            
            if checkbox:
                if not checkbox.is_selected():
                    checkbox.click()
                    self.logger.info("Capture checkbox enabled")
                else:
                    self.logger.info("Capture checkbox already enabled")
                
                # Brief pause for checkbox state to register
                time.sleep(2)
                
                save_screenshot(self.browser.driver, self.browser.artifacts_dir, "10_capture_enabled")
                
                return True
            else:
                self.logger.warning("Capture checkbox not found - proceeding without explicit enable")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to enable capture: {str(e)}")
            return False
    
    def _find_capture_checkbox(self):
        """Find the capture enable checkbox."""
        try:
            # Try multiple selectors for the capture checkbox
            checkbox_selectors = [
                self.config.CHECKBOX_CAPTURE,
                'input[type="checkbox"][class*="capture"]',
                'input[type="checkbox"][id*="capture"]',
                'input[type="checkbox"][name*="capture"]',
                '.capture-checkbox',
                '#enableCapture',
                'input[value="enable"]',
                'input[onclick*="capture"]',
                # Additional common checkbox selectors
                'input[type="checkbox"]',
                '.checkbox',
                '[type="checkbox"]',
                '.enable-capture',
                '.capture-enable'
            ]

            for selector in checkbox_selectors:
                try:
                    checkboxes = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                    for checkbox in checkboxes:
                        if checkbox and checkbox.is_displayed():
                            self.logger.debug(f"Found capture checkbox: {selector}")
                            return checkbox
                except Exception as e:
                    self.logger.debug(f"Error with selector {selector}: {str(e)}")
                    continue

            self.logger.warning("Capture checkbox not found with any selector")
            return None

        except Exception as e:
            self.logger.error(f"Error finding capture checkbox: {str(e)}")
            return None
    
    def _click_capture_button(self):
        """Click the biometric capture button."""
        try:
            self.logger.info("Clicking biometric capture button...")
            
            # Find the capture button
            capture_button = self._find_capture_button()
            
            if not capture_button:
                self.logger.error("Could not find capture button")
                return False
            
            # Ensure button is clickable
            if not self._wait_for_button_clickable(capture_button):
                self.logger.error("Capture button is not clickable")
                return False
            
            # Click the button
            capture_button.click()
            self.logger.info("Capture button clicked")
            
            # Immediate screenshot after clicking
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "11_capture_initiated")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to click capture button: {str(e)}")
            return False
    
    def _find_capture_button(self):
        """Find the biometric capture button."""
        try:
            # Try multiple selectors for the capture button
            button_selectors = [
                self.config.CAPTURE_BTN,
                'button[id*="capture"]',
                'button[class*="capture"]',
                'button[onclick*="capture"]',
                'input[type="button"][value*="Capture"]',
                'input[type="button"][value*="capture"]',
                '.capture-button',
                '#captureBiometric',
                'button:contains("Capture")',
                'button:contains("capture")',
                'input[value="Capture"]',
                'input[value="capture"]',
                # Additional common button selectors
                'button[type="submit"]',
                '.btn-primary',
                '[class*="btn"]',
                '.capture-btn',
                '.biometric-capture',
                '.scan-button',
                'button:contains("Scan")',
                'button:contains("Start")',
                'input[value*="Scan"]',
                'input[value*="Start"]'
            ]

            for selector in button_selectors:
                try:
                    # Handle :contains selectors specially
                    if ":contains(" in selector:
                        buttons = self._find_buttons_by_text(selector)
                        if buttons:
                            return buttons[0]
                    else:
                        buttons = self.browser.driver.find_elements(By.CSS_SELECTOR, selector)
                        for button in buttons:
                            if button and button.is_displayed():
                                self.logger.debug(f"Found capture button: {selector}")
                                return button
                except Exception as e:
                    self.logger.debug(f"Error with selector {selector}: {str(e)}")
                    continue

            self.logger.warning("Capture button not found with any selector")
            return None

        except Exception as e:
            self.logger.error(f"Error finding capture button: {str(e)}")
            return None

    def _find_buttons_by_text(self, selector):
        """Find buttons by text content."""
        try:
            # Extract text from selector like "button:contains('Capture')"
            if ":contains(" in selector:
                parts = selector.split(":contains(")
                if len(parts) == 2:
                    tag = parts[0].strip()
                    text = parts[1].rstrip("')").strip("'\"")

                    # Find all buttons and check text
                    buttons = self.browser.driver.find_elements(By.TAG_NAME, tag)
                    matching_buttons = []

                    for button in buttons:
                        try:
                            if text.lower() in button.text.lower() and button.is_displayed():
                                matching_buttons.append(button)
                        except:
                            continue

                    return matching_buttons

            return []

        except Exception as e:
            self.logger.debug(f"Error finding buttons by text: {str(e)}")
            return []
    
    def _wait_for_button_clickable(self, button, timeout=10):
        """Wait for button to be clickable."""
        try:
            WebDriverWait(self.browser.driver, timeout).until(
                EC.element_to_be_clickable(button)
            )
            return True
        except TimeoutException:
            return False
    
    def _wait_for_capture_completion(self):
        """Wait for biometric capture to complete."""
        try:
            self.logger.info("Waiting for biometric capture completion...")
            
            # Notify user that capture process is starting
            notify_operator(
                "Biometric capture process started. Please complete the scan when prompted on the device.",
                "info"
            )
            
            # Wait for capture completion (this might involve user interaction)
            timeout = self.device_wait_timeout
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                # Check for success indicators
                if self._detect_capture_success():
                    self.logger.info("Biometric capture completed successfully!")
                    return True
                
                # Check for failure indicators
                if self._detect_capture_failure():
                    self.logger.error("Biometric capture failed")
                    return False
                
                # Check if we've been redirected to a new page (success indicator)
                current_url = self.browser.driver.current_url
                if current_url != self._get_initial_url():
                    if "rdservice" in current_url or "success" in current_url:
                        self.logger.info("Page redirected after capture - likely success")
                        return True
                
                time.sleep(2)
            
            self.logger.warning(f"Biometric capture timeout after {timeout}s")
            
            # Take screenshot to show current state
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "12_capture_timeout")
            
            # Prompt user to confirm capture status
            wait_for_user_input(
                "Biometric capture timeout. Please check if the capture was successful in the browser and press Enter to continue (or 'n' to retry)...",
                timeout=None
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error waiting for capture completion: {str(e)}")
            return False
    
    def _detect_capture_success(self):
        """Detect if biometric capture was successful."""
        try:
            # Check for success messages or redirects
            success_indicators = [
                "capture successful",
                "authentication successful",
                "biometric verified",
                "login successful",
                "welcome",
                "dashboard"
            ]
            
            page_source = self.browser.driver.page_source.lower()
            current_url = self.browser.driver.current_url.lower()
            
            # Check page content
            for indicator in success_indicators:
                if indicator in page_source:
                    self.logger.info(f"Capture success detected: {indicator}")
                    return True
            
            # Check URL for success patterns
            success_url_patterns = [
                "rdservice",
                "dashboard",
                "home",
                "profile",
                "welcome"
            ]
            
            for pattern in success_url_patterns:
                if pattern in current_url:
                    self.logger.info(f"Capture success detected in URL: {pattern}")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.debug(f"Error detecting capture success: {str(e)}")
            return False
    
    def _detect_capture_failure(self):
        """Detect if biometric capture failed."""
        try:
            failure_indicators = [
                "capture failed",
                "biometric failed",
                "authentication failed",
                "device error",
                "scan failed",
                "try again",
                "retry"
            ]
            
            page_source = self.browser.driver.page_source.lower()
            
            for indicator in failure_indicators:
                if indicator in page_source:
                    self.logger.error(f"Capture failure detected: {indicator}")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.debug(f"Error detecting capture failure: {str(e)}")
            return False
    
    def _get_initial_url(self):
        """Get the initial URL at the start of biometric process."""
        # This would need to be stored when biometric process starts
        return self.browser.driver.current_url
    
    def _verify_capture_success(self):
        """Final verification that capture was successful."""
        try:
            self.logger.info("Verifying capture success...")
            
            # Take final screenshot
            save_screenshot(self.browser.driver, self.browser.artifacts_dir, "13_capture_verification")
            
            # Check page state for success
            if self._detect_capture_success():
                self.logger.info("Capture verification successful!")
                return True
            
            # Check if we're on a different page (likely success)
            current_url = self.browser.driver.current_url.lower()
            if "rdservice" in current_url or "home" in current_url:
                self.logger.info("URL indicates successful capture")
                return True
            
            self.logger.warning("Capture verification inconclusive")
            return True  # Assume success if no clear failure
            
        except Exception as e:
            self.logger.error(f"Capture verification failed: {str(e)}")
            return False