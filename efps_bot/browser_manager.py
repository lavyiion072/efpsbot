"""
EFPS Bot Browser Manager
========================

Handles all browser operations including WebDriver management, navigation,
cookie handling, and session persistence.
"""

import time
import json
import logging
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager


class BrowserManager:
    """
    Manages browser operations, WebDriver lifecycle, and session persistence.
    
    This class provides a robust browser management system that supports
    both Chrome and Edge browsers, with cookie persistence and various
    configuration options.
    """
    
    def __init__(self, headless=False, profile_dir=None, artifacts_dir=None, browser="auto"):
        """
        Initialize Browser Manager.

        Args:
            headless (bool): Run browser in headless mode
            profile_dir (str): Path to persistent browser profile
            artifacts_dir (Path): Directory for storing artifacts
        """
        self.headless = headless
        # Expand environment variables (e.g., %USERNAME%) and ~ in profile_dir
        try:
            import os
            self.profile_dir = os.path.expandvars(os.path.expanduser(profile_dir)) if profile_dir else None
        except Exception:
            self.profile_dir = profile_dir
        self.artifacts_dir = artifacts_dir
        self.browser = browser
        self.driver = None
        self.wait = None
        self.logger = logging.getLogger(__name__)

        # Cookie file path
        self.cookies_file = Path("cookies") / "efps_cookies.json"
        self.cookies_file.parent.mkdir(exist_ok=True)

        self.logger.info(f"BrowserManager initialized - Headless: {headless}, Profile: {profile_dir}, Browser: {browser}")
    
    def initialize_driver(self, browser="auto"):
        """
        Initialize the WebDriver with appropriate configuration.
        
        Args:
            browser (str): Browser to use ('chrome', 'edge', or 'auto')
            
        Returns:
            webdriver: Initialized WebDriver instance
        """
        try:
            # Use specified browser, or auto-detect if set to "auto"
            if self.browser == "auto":
                browser_to_use = self._detect_browser()
            else:
                browser_to_use = self.browser

            self.logger.info(f"Using browser: {browser_to_use}")

            try:
                if browser_to_use.lower() == "chrome":
                    self.driver = self._setup_chrome_driver()
                elif browser_to_use.lower() == "edge":
                    self.driver = self._setup_edge_driver()
                else:
                    raise ValueError(f"Unsupported browser: {browser_to_use}")
            except Exception as e:
                # If user explicitly requested a browser, do not silently fallback
                if self.browser and self.browser.lower() in ("chrome", "edge") and self.browser.lower() == browser_to_use.lower():
                    self.logger.error(f"Failed to setup {browser_to_use}: {str(e)}")
                    raise
                # Only fallback when set to auto
                self.logger.warning(f"Failed to setup {browser_to_use}, trying fallback browser: {str(e)}")
                if browser_to_use.lower() == "edge":
                    try:
                        self.driver = self._setup_chrome_driver()
                        browser_to_use = "chrome"
                        self.logger.info(f"Fallback to Chrome successful")
                    except Exception as e2:
                        raise Exception(f"All browser setup methods failed. Edge: {str(e)}, Chrome: {str(e2)}")
                else:
                    try:
                        self.driver = self._setup_edge_driver()
                        browser_to_use = "edge"
                        self.logger.info(f"Fallback to Edge successful")
                    except Exception as e2:
                        raise Exception(f"All browser setup methods failed. Chrome: {str(e)}, Edge: {str(e2)}")
            
            # Initialize wait object with default timeout
            self.wait = WebDriverWait(self.driver, 20)
            
            # Set page load timeout
            self.driver.set_page_load_timeout(30)

            # Set script timeout
            self.driver.set_script_timeout(30)

            # Execute JavaScript to remove webdriver property and make browser appear more legitimate
            try:
                # Browser-specific automation masking
                browser_name = self.driver.capabilities.get('browserName', '').lower()

                if browser_name == 'chrome':
                    # Chrome-specific masking - less aggressive to avoid detection
                    self.driver.execute_script("""
                        // Remove webdriver property
                        Object.defineProperty(navigator, 'webdriver', {get: () => undefined});

                        // Mock basic navigator properties
                        Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
                        Object.defineProperty(navigator, 'platform', {get: () => 'Win32'});

                        // Remove obvious automation indicators
                        const propsToDelete = [
                            'cdc_adoQpoasnfa76pfcZLmcfl_Array',
                            'cdc_adoQpoasnfa76pfcZLmcfl_JSON',
                            'cdc_adoQpoasnfa76pfcZLmcfl_Object',
                            'cdc_adoQpoasnfa76pfcZLmcfl_Proxy',
                            'cdc_adoQpoasnfa76pfcZLmcfl_Symbol'
                        ];

                        propsToDelete.forEach(prop => {
                            try {
                                delete window[prop];
                            } catch(e) {}
                        });

                        // Mock chrome object
                        if (typeof chrome !== 'undefined') {
                            chrome.csi = function(){};
                            chrome.loadTimes = function(){};
                            chrome.app = {isInstalled: false};
                        }
                    """)
                elif browser_name == 'microsoftedge' or browser_name == 'edge':
                    # Edge-specific masking - minimal to avoid triggering detection
                    self.driver.execute_script("""
                        // Remove webdriver property
                        Object.defineProperty(navigator, 'webdriver', {get: () => undefined});

                        // Mock basic navigator properties
                        Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
                        Object.defineProperty(navigator, 'platform', {get: () => 'Win32'});

                        // Remove minimal automation indicators for Edge
                        const propsToDelete = [
                            'webdriver',
                            '__webdriver_script_fn'
                        ];

                        propsToDelete.forEach(prop => {
                            try {
                                delete window[prop];
                                delete navigator[prop];
                            } catch(e) {}
                        });

                        // Mock Edge specific objects minimally
                        if (typeof edge !== 'undefined') {
                            edge.csi = function(){};
                            edge.app = {isInstalled: false};
                        }
                    """)
                else:
                    # Generic masking for other browsers
                    self.driver.execute_script("""
                        Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                        Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
                        Object.defineProperty(navigator, 'platform', {get: () => 'Win32'});
                    """)

                self.logger.info(f"Successfully masked automation indicators for {browser_name}")
            except Exception as e:
                self.logger.warning(f"Could not mask automation indicators: {str(e)}")
            
            self.logger.info(f"WebDriver initialized successfully: {self.driver.capabilities['browserName']}")
            
            return self.driver
            
        except Exception as e:
            self.logger.error(f"Failed to initialize WebDriver: {str(e)}")
            raise
    
    def _detect_browser(self):
        """Detect available browser on the system."""
        import subprocess
        import platform

        system = platform.system().lower()

        if system == "windows":
            # Prefer Chrome first
            chrome_paths = [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
            ]

            for path in chrome_paths:
                if Path(path).exists():
                    self.logger.info(f"Found Chrome at: {path}")
                    return "chrome"

            # Check for Edge as fallback
            edge_paths = [
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
            ]

            for path in edge_paths:
                if Path(path).exists():
                    self.logger.info(f"Found Edge at: {path}")
                    return "edge"

        # Try to find browsers in PATH - Chrome first
        try:
            result = subprocess.run(['where', 'chrome'], capture_output=True, text=True, timeout=5)
            if result.returncode == 0 and 'chrome.exe' in result.stdout:
                self.logger.info("Found Chrome in PATH")
                return "chrome"
        except:
            pass

        try:
            result = subprocess.run(['where', 'msedge'], capture_output=True, text=True, timeout=5)
            if result.returncode == 0 and 'msedge.exe' in result.stdout:
                self.logger.info("Found Edge in PATH")
                return "edge"
        except:
            pass

        # Default to Chrome if detection fails
        self.logger.warning("Could not detect browser, defaulting to Chrome")
        return "chrome"
    
    def _setup_chrome_driver(self):
        """Setup Chrome WebDriver with optimal configuration."""
        options = ChromeOptions()

        # Basic options
        if self.headless:
            options.add_argument("--headless=new")  # Use new headless mode
        else:
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")

        # Minimal, user-like options
        options.add_argument("--start-maximized")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-software-rasterizer")

        # Avoid the "automated testing" infobar and extension, keep security defaults
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--disable-blink-features=AutomationControlled")

        # Window size
        options.add_argument("--window-size=1920,1080")

        # User profile: default to the real Chrome profile if none provided
        import os
        import shutil
        if not self.profile_dir:
            local_appdata = os.environ.get('LOCALAPPDATA')
            if local_appdata:
                default_profile = os.path.join(local_appdata, 'Google', 'Chrome', 'User Data')
                if os.path.exists(default_profile):
                    self.profile_dir = default_profile
                    self.logger.info(f"Using default Chrome user profile: {self.profile_dir}")

        # Chrome forbids remote debugging with the default data directory. To keep a
        # real profile experience, we clone the Default profile into a non-default
        # data directory under our project on first run and use that going forward.
        if self.profile_dir:
            try:
                default_data_dir = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Google', 'Chrome', 'User Data')
                is_default_data_dir = os.path.normcase(os.path.normpath(self.profile_dir)) == os.path.normcase(os.path.normpath(default_data_dir))

                if is_default_data_dir:
                    # Create a non-default data dir under artifacts or project cache
                    mirror_root = os.path.join(os.getcwd(), 'chrome_profile_cache')
                    mirror_data_dir = os.path.join(mirror_root, 'User Data (Automation)')
                    mirror_default_profile = os.path.join(mirror_data_dir, 'Default')
                    source_default_profile = os.path.join(self.profile_dir, 'Default')

                    os.makedirs(mirror_data_dir, exist_ok=True)

                    # One-time clone of Default profile to mirror location
                    if os.path.exists(source_default_profile) and not os.path.exists(mirror_default_profile):
                        self.logger.info("Cloning Chrome Default profile to non-default data directory for automation...")
                        try:
                            shutil.copytree(source_default_profile, mirror_default_profile)
                            self.logger.info("Profile clone completed")
                        except Exception as clone_err:
                            self.logger.warning(f"Profile clone failed ({clone_err}), proceeding with empty profile dir")

                    # Use the mirrored non-default data directory with Default profile
                    options.add_argument(f"--user-data-dir={mirror_data_dir}")
                    options.add_argument("--profile-directory=Default")
                    self.logger.info(f"Using mirrored Chrome data dir: {mirror_data_dir}")
                else:
                    # Provided path is already non-default; use as-is
                    options.add_argument(f"--user-data-dir={self.profile_dir}")
                    options.add_argument("--profile-directory=Default")
            except Exception as e:
                # Best-effort: fall back to provided path
                options.add_argument(f"--user-data-dir={self.profile_dir}")
                options.add_argument("--profile-directory=Default")

        # Use the installed Chrome application directly
        import os
        chrome_exe_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        if not os.path.exists(chrome_exe_path):
            chrome_exe_path = r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"

        if os.path.exists(chrome_exe_path):
            self.logger.info(f"Using Chrome from: {chrome_exe_path}")
            options.binary_location = chrome_exe_path
        else:
            self.logger.warning("Chrome executable not found at expected location")

        # Keep security defaults (do not disable web security or SSL checks)

        try:
            # Try system Chrome driver first
            self.logger.info("Trying system Chrome driver...")
            service = ChromeService(executable_path="chromedriver.exe")
            return webdriver.Chrome(service=service, options=options)
        except Exception as e1:
            self.logger.warning(f"System Chrome driver failed: {str(e1)}")
            try:
                # Fallback to webdriver-manager with correct path
                self.logger.info("Trying webdriver-manager Chrome driver...")
                driver_path = ChromeDriverManager().install()
                # Ensure we use the correct executable, not a text file
                if "THIRD_PARTY_NOTICES" in driver_path:
                    # Find the actual chromedriver.exe in the same directory
                    import os
                    driver_dir = os.path.dirname(driver_path)
                    correct_driver = os.path.join(driver_dir, "chromedriver.exe")
                    if os.path.exists(correct_driver):
                        driver_path = correct_driver
                    else:
                        # Try to find chromedriver.exe in parent directory
                        parent_dir = os.path.dirname(driver_dir)
                        correct_driver = os.path.join(parent_dir, "chromedriver.exe")
                        if os.path.exists(correct_driver):
                            driver_path = correct_driver

                service = ChromeService(executable_path=driver_path)
                self.logger.info(f"ChromeDriver path: {driver_path}")
                return webdriver.Chrome(service=service, options=options)
            except Exception as e2:
                self.logger.error(f"Webdriver-manager Chrome driver failed: {str(e2)}")
                raise Exception(f"All Chrome driver setup methods failed. System: {str(e1)}, Webdriver-manager: {str(e2)}")

    def _setup_chrome_fallback(self, options):
        """Fallback Chrome setup methods."""
        try:
            self.logger.info("Trying Chrome fallback setup...")

            # Method 1: Try without service (let Selenium find chromedriver)
            try:
                return webdriver.Chrome(options=options)
            except Exception as e1:
                self.logger.warning(f"Chrome fallback method 1 failed: {str(e1)}")

            # Method 2: Try with system PATH chromedriver
            try:
                from selenium.webdriver.chrome.service import Service
                service = Service(executable_path="chromedriver.exe")
                return webdriver.Chrome(service=service, options=options)
            except Exception as e2:
                self.logger.warning(f"Chrome fallback method 2 failed: {str(e2)}")

            # Method 3: Try Edge as fallback
            self.logger.info("Trying Edge browser as fallback...")
            return self._setup_edge_driver()

        except Exception as e:
            self.logger.error(f"All Chrome setup methods failed: {str(e)}")
            raise
    
    def _setup_edge_driver(self):
        """Setup Edge WebDriver with optimal configuration."""
        options = EdgeOptions()

        # Use the installed Edge application directly
        import os
        edge_exe_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
        if not os.path.exists(edge_exe_path):
            edge_exe_path = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"

        if os.path.exists(edge_exe_path):
            self.logger.info(f"Using Edge from: {edge_exe_path}")
            options.binary_location = edge_exe_path
        else:
            self.logger.warning("Edge executable not found at expected location")

        options.use_chromium = True

        # Essential options to make browser appear normal (not automated)
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-web-security")
        options.add_argument("--disable-features=VizDisplayCompositor")
        options.add_argument("--disable-extensions")
        options.add_argument("--no-first-run")
        options.add_argument("--no-default-browser-check")
        options.add_argument("--disable-default-apps")
        options.add_argument("--disable-background-timer-throttling")
        options.add_argument("--disable-backgrounding-occluded-windows")
        options.add_argument("--disable-renderer-backgrounding")
        options.add_argument("--disable-field-trial-config")
        options.add_argument("--disable-back-forward-cache")
        options.add_argument("--disable-hang-monitor")
        options.add_argument("--disable-ipc-flooding-protection")
        options.add_argument("--disable-popup-blocking")
        options.add_argument("--disable-prompt-on-repost")
        options.add_argument("--force-renderer-accessibility")
        options.add_argument("--metrics-recording-only")
        options.add_argument("--no-crash-upload")
        options.add_argument("--disable-logging")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-software-rasterizer")

        # Security options for EFPS compatibility
        options.add_argument("--ignore-certificate-errors")
        options.add_argument("--ignore-ssl-errors")
        options.add_argument("--ignore-certificate-errors-spki-list")
        options.add_argument("--ignore-ssl-errors-ignore-untrusted")
        options.add_argument("--allow-running-insecure-content")

        # Window size
        options.add_argument("--window-size=1920,1080")

        # User profile
        if self.profile_dir:
            options.add_argument(f"--user-data-dir={self.profile_dir}")

        # Use temporary profile to avoid Edge crashes
        self.logger.info("Using temporary Edge profile to avoid crashes")

        # Check for Edge driver in common locations
        driver_paths = [
            "msedgedriver.exe",  # Current directory
            r"C:\Windows\System32\msedgedriver.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedgedriver.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedgedriver.exe",
            os.path.join(os.getcwd(), "msedgedriver.exe"),
        ]

        # Try to use local Edge driver first
        for driver_path in driver_paths:
            if os.path.exists(driver_path):
                try:
                    self.logger.info(f"Trying local Edge driver at: {driver_path}")
                    service = EdgeService(executable_path=driver_path)
                    return webdriver.Edge(service=service, options=options)
                except Exception as e:
                    self.logger.warning(f"Local Edge driver at {driver_path} failed: {str(e)}")
                    continue

        # Try to use system Edge driver (in PATH)
        try:
            self.logger.info("Trying system Edge driver...")
            service = EdgeService(executable_path="msedgedriver.exe")
            return webdriver.Edge(service=service, options=options)
        except Exception as e1:
            self.logger.warning(f"System Edge driver failed: {str(e1)}")
            try:
                # Fallback to webdriver-manager
                self.logger.info("Trying webdriver-manager Edge driver...")
                service = EdgeService(EdgeChromiumDriverManager().install())
                return webdriver.Edge(service=service, options=options)
            except Exception as e2:
                self.logger.error(f"Webdriver-manager Edge driver failed: {str(e2)}")
                raise Exception(f"All Edge driver setup methods failed. System: {str(e1)}, Webdriver-manager: {str(e2)}")
    
    def navigate_to(self, url):
        """
        Navigate to a URL with error handling.
        
        Args:
            url (str): URL to navigate to
        """
        try:
            self.logger.info(f"Navigating to: {url}")
            self.driver.get(url)
            
            # Wait for page to be in a reasonable state
            time.sleep(2)
            
            self.logger.info(f"Successfully navigated to: {self.driver.current_url}")
            
        except Exception as e:
            self.logger.error(f"Failed to navigate to {url}: {str(e)}")
            raise
    
    def wait_for_element(self, selector, timeout=20, by=By.CSS_SELECTOR):
        """
        Wait for an element to be present and return it.
        
        Args:
            selector (str): Element selector
            timeout (int): Wait timeout in seconds
            by (By): Selenium By selector type
            
        Returns:
            WebElement: Found element
        """
        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, selector))
            )
            return element
        except Exception as e:
            self.logger.warning(f"Element not found: {selector} - {str(e)}")
            return None
    
    def wait_for_clickable(self, selector, timeout=20, by=By.CSS_SELECTOR):
        """
        Wait for an element to be clickable.
        
        Args:
            selector (str): Element selector
            timeout (int): Wait timeout in seconds
            by (By): Selenium By selector type
            
        Returns:
            WebElement: Clickable element
        """
        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable((by, selector))
            )
            return element
        except Exception as e:
            self.logger.warning(f"Element not clickable: {selector} - {str(e)}")
            return None
    
    def save_cookies(self):
        """Save current session cookies to file."""
        try:
            cookies = self.driver.get_cookies()
            
            with open(self.cookies_file, 'w') as f:
                json.dump(cookies, f, indent=2)
            
            self.logger.info(f"Saved {len(cookies)} cookies to {self.cookies_file}")
            
        except Exception as e:
            self.logger.error(f"Failed to save cookies: {str(e)}")
            raise
    
    def load_cookies(self):
        """
        Load saved cookies and add them to current session.
        
        Returns:
            bool: True if cookies were loaded successfully
        """
        try:
            if not self.cookies_file.exists():
                self.logger.info("No cookie file found")
                return False
            
            with open(self.cookies_file, 'r') as f:
                cookies = json.load(f)
            
            # Navigate to the domain first (required by Selenium)
            self.driver.get("https://efps.gujarat.gov.in/loginroutingmanager/")
            
            # Add cookies
            for cookie in cookies:
                try:
                    self.driver.add_cookie(cookie)
                except Exception as e:
                    self.logger.warning(f"Could not add cookie {cookie.get('name')}: {str(e)}")
            
            self.logger.info(f"Loaded {len(cookies)} cookies from {self.cookies_file}")
            
            # Navigate to login page to check session validity
            self.driver.get("https://efps.gujarat.gov.in/loginroutingmanager/Login")
            time.sleep(3)
            
            return True
            
        except Exception as e:
            self.logger.warning(f"Failed to load cookies: {str(e)}")
            return False
    
    def clear_cookies(self):
        """Clear all cookies from current session."""
        try:
            self.driver.delete_all_cookies()
            self.logger.info("Cleared all cookies")
        except Exception as e:
            self.logger.error(f"Failed to clear cookies: {str(e)}")
    
    def close(self):
        """Close the browser and clean up resources."""
        try:
            if self.driver:
                self.driver.quit()
                self.logger.info("Browser closed successfully")
        except Exception as e:
            self.logger.warning(f"Error closing browser: {str(e)}")
    
    def get_page_source(self):
        """
        Get current page source.
        
        Returns:
            str: HTML source of current page
        """
        try:
            return self.driver.page_source
        except Exception as e:
            self.logger.error(f"Failed to get page source: {str(e)}")
            return ""
    
    def execute_script(self, script, *args):
        """
        Execute JavaScript in the browser.
        
        Args:
            script (str): JavaScript code to execute
            *args: Arguments to pass to the script
            
        Returns:
            Any: Script execution result
        """
        try:
            return self.driver.execute_script(script, *args)
        except Exception as e:
            self.logger.error(f"Script execution failed: {str(e)}")
            return None
    
    def take_screenshot(self, filename=None):
        """
        Take a screenshot of the current page.
        
        Args:
            filename (str): Optional filename for the screenshot
            
        Returns:
            str: Path to saved screenshot
        """
        try:
            if not filename:
                timestamp = int(time.time())
                filename = f"screenshot_{timestamp}.png"
            
            filepath = Path("screenshots") / filename
            filepath.parent.mkdir(exist_ok=True)
            
            self.driver.save_screenshot(str(filepath))
            self.logger.info(f"Screenshot saved: {filepath}")
            
            return str(filepath)
            
        except Exception as e:
            self.logger.error(f"Failed to take screenshot: {str(e)}")
            return None