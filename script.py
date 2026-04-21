import os
import time
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import json
import re

class WebLinkExtractor:
    def __init__(self):
        self.driver = None
        self.captured_urls = set()  # URLs captured from network monitoring
        self.setup_driver()
    
    def find_chrome_binary(self):
        """Find Chrome binary in common installation paths"""
        possible_paths = [
            # Windows paths
            os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        return None
    
    def find_edge_binary(self):
        """Find Edge binary in common installation paths"""
        possible_paths = [
            os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        return None
    
    def setup_driver(self):
        """Setup WebDriver with Chrome or Edge fallback"""
        # Try Edge first (usually pre-installed on Windows and works better in corporate environments)
        edge_binary = self.find_edge_binary()
        
        if edge_binary:
            print(f"✅ Found Edge at: {edge_binary}")
            try:
                self.driver = self._setup_edge_driver(edge_binary)
                print("✅ Edge WebDriver initialized successfully")
                return
            except Exception as e:
                print(f"⚠️ Failed to setup Edge: {str(e)}")
        else:
            print("⚠️ Edge not found in standard locations")
        
        # Try Chrome as fallback
        chrome_binary = self.find_chrome_binary()
        
        if chrome_binary:
            print(f"✅ Found Chrome at: {chrome_binary}")
            try:
                self.driver = self._setup_chrome_driver(chrome_binary)
                print("✅ Chrome WebDriver initialized successfully")
                return
            except Exception as e:
                print(f"⚠️ Failed to setup Chrome: {str(e)}")
        else:
            print("⚠️ Chrome not found in standard locations")
        
        raise WebDriverException(
            "Could not initialize any browser. Please ensure Edge or Chrome is installed:\n"
            "  - Edge: https://www.microsoft.com/edge\n"
            "  - Chrome: https://www.google.com/chrome/"
        )
    
    def _setup_chrome_driver(self, binary_path=None):
        """Setup Chrome WebDriver using Selenium's built-in driver management"""
        chrome_options = ChromeOptions()
        
        if binary_path:
            chrome_options.binary_location = binary_path
        
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument("--disable-web-security")
        chrome_options.add_argument("--allow-running-insecure-content")
        chrome_options.add_argument("--disable-extensions")
        
        # Enable performance logging for network monitoring
        chrome_options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})
        
        # For network compatibility
        chrome_options.add_argument("--ignore-certificate-errors")
        chrome_options.add_argument("--ignore-ssl-errors")
        
        # Selenium 4.6+ automatically manages drivers - no need for webdriver-manager
        driver = webdriver.Chrome(options=chrome_options)
        
        # Execute script to remove webdriver property
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        return driver
    
    def _setup_edge_driver(self, binary_path=None):
        """Setup Edge WebDriver using Selenium's built-in driver management"""
        edge_options = EdgeOptions()
        
        if binary_path:
            edge_options.binary_location = binary_path
        
        edge_options.add_argument("--disable-blink-features=AutomationControlled")
        edge_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        edge_options.add_experimental_option('useAutomationExtension', False)
        edge_options.add_argument("--disable-web-security")
        edge_options.add_argument("--allow-running-insecure-content")
        edge_options.add_argument("--disable-extensions")
        
        # Enable performance logging for network monitoring
        edge_options.set_capability('ms:loggingPrefs', {'performance': 'ALL'})
        
        # For network compatibility
        edge_options.add_argument("--ignore-certificate-errors")
        edge_options.add_argument("--ignore-ssl-errors")
        
        # Selenium 4.6+ automatically manages drivers - no need for webdriver-manager
        driver = webdriver.Edge(options=edge_options)
        
        # Execute script to remove webdriver property
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        return driver
    
    def is_epam_url(self, url):
        """Check if URL is from EPAM domain"""
        epam_domains = ['epam.com', 'epam-group.com', 'epam.by', 'epam.ru', 'epam.ua']
        parsed_url = urlparse(url)
        return any(domain in parsed_url.netloc.lower() for domain in epam_domains)
    
    def handle_epam_sso(self, url):
        """Handle EPAM SSO authentication"""
        print("🔐 EPAM domain detected. Handling SSO authentication...")
        
        try:
            self.driver.get(url)
            
            # Wait for potential SSO redirect
            time.sleep(3)
            
            # Check if we're on SSO login page
            current_url = self.driver.current_url
            if 'login' in current_url.lower() or 'sso' in current_url.lower() or 'auth' in current_url.lower():
                print("🔑 SSO login page detected. Please complete authentication in the browser window.")
                print("⏳ Waiting for authentication to complete...")
                
                # Wait for user to complete authentication
                # We'll wait until URL changes from login page or specific elements appear
                wait = WebDriverWait(self.driver, 300)  # 5 minutes timeout
                
                try:
                    # Wait until we're no longer on login page
                    wait.until(lambda driver: 'login' not in driver.current_url.lower() and 
                                            'sso' not in driver.current_url.lower() and
                                            'auth' not in driver.current_url.lower())
                    print("✅ Authentication successful!")
                    
                except TimeoutException:
                    print("⚠️ Authentication timeout. Proceeding anyway...")
            
            return True
            
        except Exception as e:
            print(f"❌ Error during SSO authentication: {str(e)}")
            return False
    
    def extract_static_links(self, soup, base_url):
        """Extract static links from HTML"""
        links = set()
        
        # Find all anchor tags
        for link in soup.find_all('a', href=True):
            href = link['href']
            full_url = urljoin(base_url, href)
            links.add(full_url)
        
        # Find links in other elements
        for element in soup.find_all(['link', 'area'], href=True):
            href = element['href']
            full_url = urljoin(base_url, href)
            links.add(full_url)
        
        return links
    
    def extract_dynamic_links(self, base_url):
        """Extract dynamic links by clicking elements and monitoring navigation"""
        dynamic_links = set()
        
        try:
            # Store original URL and window handle
            original_url = self.driver.current_url
            original_window = self.driver.current_window_handle
            
            # PRIORITY: First, specifically target "Watch Recording" buttons
            print("🎬 Looking for 'Watch Recording' buttons...")
            watch_recording_links = self._click_watch_recording_buttons(original_url, original_window)
            dynamic_links.update(watch_recording_links)
            
            # Then get other clickable elements
            print("🔍 Finding other clickable elements...")
            clickable_elements = self._get_all_clickable_elements()
            
            print(f"🖱️ Found {len(clickable_elements)} clickable elements. Starting click simulation...")
            
            # Click each element and monitor URL changes
            clicked_count = 0
            for i, element in enumerate(clickable_elements):
                try:
                    if not element.is_displayed() or not element.is_enabled():
                        continue
                    
                    # Get element info for logging
                    elem_text = ""
                    try:
                        elem_text = element.text[:40] if element.text else ""
                        elem_tag = element.tag_name
                        elem_class = element.get_attribute('class') or ""
                    except:
                        elem_tag = "unknown"
                        elem_class = ""
                    
                    # Skip obvious non-navigation elements
                    skip_classes = ['cookie', 'consent', 'close', 'dismiss', 'modal', 'popup', 'newsletter', 'subscribe']
                    if any(skip in elem_class.lower() for skip in skip_classes):
                        continue
                    
                    # Store current state
                    current_url = self.driver.current_url
                    current_windows = set(self.driver.window_handles)
                    
                    # Scroll element into view
                    try:
                        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'});", element)
                        time.sleep(0.2)
                    except:
                        continue
                    
                    # Click using JavaScript
                    try:
                        self.driver.execute_script("arguments[0].click();", element)
                        clicked_count += 1
                    except Exception as click_err:
                        continue
                    
                    # Wait for potential navigation/API call
                    time.sleep(1.5)
                    
                    # Check for new windows/tabs
                    new_windows = set(self.driver.window_handles)
                    if len(new_windows) > len(current_windows):
                        for window in new_windows - current_windows:
                            try:
                                self.driver.switch_to.window(window)
                                time.sleep(0.5)
                                new_url = self.driver.current_url
                                if new_url and new_url != 'about:blank' and new_url != current_url:
                                    dynamic_links.add(new_url)
                                    print(f"   🎯 New tab: {new_url}")
                                self.driver.close()
                            except:
                                pass
                        self.driver.switch_to.window(original_window)
                        time.sleep(0.3)
                    
                    # Check if URL changed in same window
                    new_url = self.driver.current_url
                    if new_url != current_url and new_url != original_url:
                        dynamic_links.add(new_url)
                        print(f"   🎯 Navigation ({elem_text[:20] if elem_text else elem_tag}): {new_url}")
                        
                        # Go back to original page
                        self.driver.back()
                        time.sleep(1)
                        
                        # Ensure we're back on original page
                        if self.driver.current_url != original_url:
                            self.driver.get(original_url)
                            time.sleep(2)
                            # Re-scroll page to load content
                            self._scroll_page_fully()
                    
                    # Progress indicator
                    if clicked_count % 10 == 0:
                        print(f"   Clicked {clicked_count} elements, found {len(dynamic_links)} links so far...")
                
                except Exception as e:
                    # Ensure we're on original page
                    try:
                        if self.driver.current_url != original_url:
                            self.driver.get(original_url)
                            time.sleep(1)
                    except:
                        pass
                    continue
            
            print(f"✅ Clicked {clicked_count} elements, captured {len(dynamic_links)} navigation URLs")
            
        except Exception as e:
            print(f"⚠️ Error in dynamic link extraction: {str(e)}")
        
        return dynamic_links
    
    def _click_watch_recording_buttons(self, original_url, original_window):
        """Specifically find and click 'Watch Recording' buttons to capture their URLs"""
        captured_links = set()
        
        try:
            # First, wait for page to fully load and scroll to load all dynamic content
            print("   Waiting for dynamic content to load...")
            time.sleep(3)
            
            # Scroll through the page again to ensure all content is loaded
            self._scroll_page_fully()
            time.sleep(2)
            
            # Debug: Print all buttons on the page
            try:
                all_buttons = self.driver.execute_script("""
                    var buttons = document.querySelectorAll('button');
                    var info = [];
                    buttons.forEach(function(btn, index) {
                        info.push({
                            index: index,
                            text: (btn.innerText || '').trim().substring(0, 50),
                            class: btn.className.substring(0, 100),
                            id: btn.id ? btn.id.substring(0, 50) : ''
                        });
                    });
                    return info;
                """)
                print(f"   DEBUG: Found {len(all_buttons)} total buttons on page")
                for btn in all_buttons:
                    if 'watch' in btn.get('text', '').lower() or 'watch' in btn.get('class', '').lower() or 'recording' in btn.get('text', '').lower():
                        print(f"   DEBUG: Potential button - text: '{btn.get('text')}', class: '{btn.get('class')}'")
            except Exception as e:
                print(f"   DEBUG error: {str(e)}")
            
            # Wait for specific button to appear using WebDriverWait
            try:
                print("   Waiting for 'Watch Recording' button to appear...")
                wait = WebDriverWait(self.driver, 10)
                wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, 'button.watch-recording, .watch-recording, button[class*="watch"]')) > 0 or
                                    len(d.find_elements(By.XPATH, "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'watch recording')]")) > 0)
                print("   Button detected!")
            except TimeoutException:
                print("   Timeout waiting for button, proceeding with search...")
            
            # Target the specific button structure found on the page
            watch_button_selectors = [
                # Exact class match for the button
                "//button[contains(@class, 'watch-recording')]",
                "//button[contains(@class, 'watch_recording')]",
                "//button[contains(@class, 'watchRecording')]",
                # Text match (case variations)
                "//button[normalize-space(.)='Watch recording']",
                "//button[normalize-space(.)='Watch Recording']",
                "//button[normalize-space(.)='WATCH RECORDING']",
                # Contains text
                "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'watch recording')]",
                # reg-button class with watch text
                "//button[contains(@class, 'reg-button')][contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'watch')]",
                # Any element with watch-recording class
                "//*[contains(@class, 'watch-recording')]",
            ]
            
            watch_buttons = []
            seen_ids = set()
            
            for selector in watch_button_selectors:
                try:
                    elements = self.driver.find_elements(By.XPATH, selector)
                    for elem in elements:
                        try:
                            elem_id = elem.id
                            if elem_id and elem_id not in seen_ids:
                                seen_ids.add(elem_id)
                                watch_buttons.append(elem)
                                print(f"   Found via XPath: {selector[:50]}...")
                        except:
                            pass
                except:
                    continue
            
            # CSS selectors targeting the specific button
            css_selectors = [
                'button.watch-recording',
                '.watch-recording',
                'button.reg-button',
                '[class*="watch-recording"]',
                '[class*="watch_recording"]',
                'button[class*="Button-module"][class*="watch"]',
            ]
            
            for selector in css_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in elements:
                        try:
                            elem_id = elem.id
                            if elem_id and elem_id not in seen_ids:
                                seen_ids.add(elem_id)
                                watch_buttons.append(elem)
                                print(f"   Found via CSS: {selector}")
                        except:
                            pass
                except:
                    continue
            
            # JavaScript search for the exact button
            try:
                js_buttons = self.driver.execute_script("""
                    var results = [];
                    
                    // Find by class 'watch-recording'
                    var byClass = document.querySelectorAll('.watch-recording, [class*="watch-recording"]');
                    byClass.forEach(function(el) { results.push(el); });
                    
                    // Find buttons with "Watch recording" text
                    var allButtons = document.querySelectorAll('button');
                    allButtons.forEach(function(btn) {
                        var text = (btn.innerText || btn.textContent || '').trim().toLowerCase();
                        if (text === 'watch recording' || text.includes('watch recording')) {
                            if (!results.includes(btn)) {
                                results.push(btn);
                            }
                        }
                    });
                    
                    return results;
                """)
                
                for elem in js_buttons:
                    try:
                        elem_id = elem.id
                        if elem_id and elem_id not in seen_ids:
                            seen_ids.add(elem_id)
                            watch_buttons.append(elem)
                            print(f"   Found via JavaScript")
                    except:
                        pass
            except Exception as e:
                print(f"   JS search error: {str(e)}")
            
            # If still not found, try finding by iterating all buttons
            if not watch_buttons:
                print("   Trying fallback: iterating all buttons...")
                try:
                    all_buttons = self.driver.find_elements(By.TAG_NAME, 'button')
                    for btn in all_buttons:
                        try:
                            btn_text = btn.text.strip().lower() if btn.text else ''
                            btn_class = btn.get_attribute('class') or ''
                            if 'watch recording' in btn_text or 'watch-recording' in btn_class:
                                elem_id = btn.id
                                if elem_id and elem_id not in seen_ids:
                                    seen_ids.add(elem_id)
                                    watch_buttons.append(btn)
                                    print(f"   Found via fallback iteration: '{btn.text[:30]}'")
                        except:
                            pass
                except Exception as e:
                    print(f"   Fallback error: {str(e)}")
            
            # Check for iframes - button might be inside an iframe
            if not watch_buttons:
                print("   Checking iframes for buttons...")
                try:
                    iframes = self.driver.find_elements(By.TAG_NAME, 'iframe')
                    for idx, iframe in enumerate(iframes):
                        try:
                            self.driver.switch_to.frame(iframe)
                            iframe_buttons = self.driver.find_elements(By.CSS_SELECTOR, 'button.watch-recording, .watch-recording')
                            if not iframe_buttons:
                                iframe_buttons = self.driver.find_elements(By.XPATH, "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'watch recording')]")
                            for btn in iframe_buttons:
                                watch_buttons.append(btn)
                                print(f"   Found in iframe {idx}")
                            self.driver.switch_to.default_content()
                        except:
                            self.driver.switch_to.default_content()
                except:
                    self.driver.switch_to.default_content()
            
            if watch_buttons:
                print(f"   ✅ Found {len(watch_buttons)} 'Watch Recording' button(s)")
            else:
                print("   ⚠️ No 'Watch Recording' buttons found")
                # Last resort: print page source snippet for debugging
                try:
                    page_source = self.driver.page_source
                    if 'watch' in page_source.lower():
                        # Find context around "watch"
                        import re
                        matches = re.findall(r'.{0,100}watch.recording.{0,100}', page_source, re.IGNORECASE)
                        if matches:
                            print(f"   DEBUG: Found 'watch recording' in page source:")
                            for m in matches[:3]:
                                print(f"   ... {m[:150]} ...")
                except:
                    pass
                return captured_links
            
            # Click each watch button and capture URL
            for i, button in enumerate(watch_buttons):
                try:
                    # Check visibility
                    if not button.is_displayed():
                        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
                        time.sleep(0.5)
                    
                    if not button.is_displayed() or not button.is_enabled():
                        print(f"   Button {i+1} not visible/enabled, skipping")
                        continue
                    
                    button_text = button.text.strip() if button.text else f"Button {i+1}"
                    button_class = button.get_attribute('class') or ''
                    print(f"   Clicking button: '{button_text}' (class: {button_class[:50]}...)")
                    
                    current_url = self.driver.current_url
                    current_windows = set(self.driver.window_handles)
                    
                    # Scroll into view
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
                    time.sleep(0.5)
                    
                    # Click the button using multiple methods
                    clicked = False
                    try:
                        self.driver.execute_script("arguments[0].click();", button)
                        clicked = True
                    except Exception as e1:
                        try:
                            button.click()
                            clicked = True
                        except Exception as e2:
                            try:
                                # Try using ActionChains
                                from selenium.webdriver.common.action_chains import ActionChains
                                actions = ActionChains(self.driver)
                                actions.move_to_element(button).click().perform()
                                clicked = True
                            except:
                                print(f"   Failed to click button: {str(e1)}")
                                continue
                    
                    if not clicked:
                        continue
                    
                    # Wait for navigation/redirect
                    time.sleep(2.5)
                    
                    # Check for new tab
                    new_windows = set(self.driver.window_handles)
                    if len(new_windows) > len(current_windows):
                        for window in new_windows - current_windows:
                            self.driver.switch_to.window(window)
                            time.sleep(1)
                            new_url = self.driver.current_url
                            if new_url and new_url != 'about:blank':
                                captured_links.add(new_url)
                                print(f"   ✅ CAPTURED (new tab): {new_url}")
                            self.driver.close()
                        self.driver.switch_to.window(original_window)
                    
                    # Check URL change in same window
                    new_url = self.driver.current_url
                    if new_url != current_url and new_url != original_url:
                        captured_links.add(new_url)
                        print(f"   ✅ CAPTURED: {new_url}")
                        
                        # Go back
                        self.driver.back()
                        time.sleep(1.5)
                        
                        if self.driver.current_url != original_url:
                            self.driver.get(original_url)
                            time.sleep(2)
                            self._scroll_page_fully()
                    else:
                        print(f"   ⚠️ No URL change detected after clicking")
                
                except Exception as e:
                    print(f"   Error clicking button: {str(e)}")
                    try:
                        if self.driver.current_url != original_url:
                            self.driver.get(original_url)
                            time.sleep(1)
                    except:
                        pass
                    continue
            
            if captured_links:
                print(f"   🎬 Captured {len(captured_links)} 'Watch Recording' URL(s)")
            
        except Exception as e:
            print(f"   Error finding Watch Recording buttons: {str(e)}")
        
        return captured_links
    
    def _get_all_clickable_elements(self):
        """Get all clickable elements on the page"""
        clickable_elements = []
        
        # Multiple strategies to find clickable elements
        selectors = [
            # Buttons with specific text
            "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'watch')]",
            "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'recording')]",
            "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'view')]",
            "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'play')]",
            "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'open')]",
            "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'details')]",
            "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'more')]",
            # Any element with these texts
            "//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'watch recording')]",
            "//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'view recording')]",
            "//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'play video')]",
            # All buttons
            "//button",
            # Links that look like buttons
            "//a[contains(@class, 'btn')]",
            "//a[contains(@class, 'button')]",
            # Divs/spans that are buttons
            "//div[@role='button']",
            "//span[@role='button']",
            "//*[@role='link']",
            # Elements with click handlers
            "//*[@onclick]",
            "//*[@ng-click]",
            "//*[@v-on:click]",
            "//*[@@click]",
            # Cards and list items that might be clickable
            "//div[contains(@class, 'card')]",
            "//li[contains(@class, 'item')]",
            "//article",
        ]
        
        seen_elements = set()
        
        for selector in selectors:
            try:
                elements = self.driver.find_elements(By.XPATH, selector)
                for elem in elements:
                    try:
                        elem_id = elem.id
                        if elem_id and elem_id not in seen_elements:
                            seen_elements.add(elem_id)
                            clickable_elements.append(elem)
                    except:
                        pass
            except:
                continue
        
        # Also use CSS selectors for modern frameworks
        css_selectors = [
            '[class*="watch"]',
            '[class*="recording"]',
            '[class*="video"]',
            '[class*="play"]',
            '[class*="talk"]',
            '[class*="event-card"]',
            '[class*="speaker"]',
            '[data-testid]',
            '[data-cy]',
        ]
        
        for selector in css_selectors:
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for elem in elements:
                    try:
                        elem_id = elem.id
                        if elem_id and elem_id not in seen_elements:
                            seen_elements.add(elem_id)
                            clickable_elements.append(elem)
                    except:
                        pass
            except:
                continue
        
        return clickable_elements
    
    def extract_all_links(self, url):
        """Main method to extract all links from a webpage"""
        print(f"🌐 Processing URL: {url}")
        
        try:
            # Check if it's an EPAM URL and handle SSO
            if self.is_epam_url(url):
                if not self.handle_epam_sso(url):
                    return None, None
            else:
                # For non-EPAM URLs, just navigate normally
                self.driver.get(url)
                time.sleep(3)
            
            # Ask user if login is required
            needs_login = input("\n🔐 Does this page require login to see all content? (y/n): ").strip().lower()
            if needs_login in ['y', 'yes']:
                self._handle_manual_login(url)
            
            # Scroll through the entire page to load lazy content
            print("📜 Scrolling page to load all content...")
            self._scroll_page_fully()
            
            # Get page source and create BeautifulSoup object
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Extract static links
            print("📄 Extracting static links...")
            static_links = self.extract_static_links(soup, url)
            
            # Extract embedded URLs from page source
            print("🔎 Extracting embedded URLs from page source...")
            embedded_links = self._extract_embedded_urls(page_source, url)
            static_links.update(embedded_links)
            
            # Extract dynamic links by clicking and monitoring
            print("⚡ Extracting dynamic links (click simulation)...")
            dynamic_links = self.extract_dynamic_links(url)
            
            # Extract API-generated links
            print("🔌 Extracting API-based links...")
            api_links = self._extract_api_links(url)
            dynamic_links.update(api_links)
            
            return static_links, dynamic_links
        
        except Exception as e:
            print(f"❌ Error processing URL: {str(e)}")
            return None, None
    
    def _handle_manual_login(self, url):
        """Handle manual login by user"""
        print("\n" + "=" * 50)
        print("🔑 MANUAL LOGIN REQUIRED")
        print("=" * 50)
        print("Please complete the login in the browser window.")
        print("The browser should be open with the page loaded.")
        print("\nSteps:")
        print("1. Click on Login/Sign In button in the browser")
        print("2. Enter your credentials")
        print("3. Complete any 2FA if required")
        print("4. Wait for the page to fully load after login")
        print("=" * 50)
        
        input("\n⏳ Press ENTER when you have completed login and the page is fully loaded...")
        
        # Refresh and navigate back to the URL to ensure we have authenticated session
        print("🔄 Refreshing page with authenticated session...")
        self.driver.get(url)
        time.sleep(5)  # Wait for page to load with auth
        
        print("✅ Proceeding with authenticated session...")
        print("=" * 50 + "\n")
    
    def _extract_api_links(self, base_url):
        """Extract links from API endpoints that the page might call"""
        api_links = set()
        
        try:
            # Common API patterns for community/event sites
            parsed_url = urlparse(base_url)
            base_domain = f"{parsed_url.scheme}://{parsed_url.netloc}"
            
            # Try to find API endpoints in the page
            api_patterns = self.driver.execute_script("""
                var apiData = {
                    links: [],
                    ids: []
                };
                
                // Check for React/Next.js data
                if (window.__NEXT_DATA__) {
                    var nextData = JSON.stringify(window.__NEXT_DATA__);
                    var urlMatches = nextData.match(/"(\/[^"]*(?:talks|events|videos|recordings)[^"]*)"/g);
                    if (urlMatches) {
                        urlMatches.forEach(function(m) {
                            apiData.links.push(m.replace(/"/g, ''));
                        });
                    }
                    var idMatches = nextData.match(/"id"\s*:\s*(\d+)/g);
                    if (idMatches) {
                        idMatches.forEach(function(m) {
                            var id = m.match(/(\d+)/);
                            if (id) apiData.ids.push(id[1]);
                        });
                    }
                }
                
                // Check for Nuxt.js data
                if (window.__NUXT__) {
                    var nuxtData = JSON.stringify(window.__NUXT__);
                    var urlMatches = nuxtData.match(/"(\/[^"]*(?:talks|events|videos|recordings)[^"]*)"/g);
                    if (urlMatches) {
                        urlMatches.forEach(function(m) {
                            apiData.links.push(m.replace(/"/g, ''));
                        });
                    }
                }
                
                // Check window object for data
                for (var key in window) {
                    try {
                        if (key.includes('data') || key.includes('state') || key.includes('store')) {
                            var val = window[key];
                            if (typeof val === 'object' && val !== null) {
                                var str = JSON.stringify(val);
                                if (str && str.length < 100000) {
                                    var matches = str.match(/"(\/[^"]*\/talks\/\d+[^"]*)"/g);
                                    if (matches) {
                                        matches.forEach(function(m) {
                                            apiData.links.push(m.replace(/"/g, ''));
                                        });
                                    }
                                    var talkMatches = str.match(/"talkId"\s*:\s*(\d+)/g);
                                    if (talkMatches) {
                                        talkMatches.forEach(function(m) {
                                            var id = m.match(/(\d+)/);
                                            if (id) apiData.ids.push(id[1]);
                                        });
                                    }
                                }
                            }
                        }
                    } catch(e) {}
                }
                
                // Search all script tags for embedded data
                var scripts = document.querySelectorAll('script');
                scripts.forEach(function(script) {
                    var content = script.innerHTML;
                    if (content) {
                        // Look for talk IDs
                        var talkIdMatches = content.match(/["']?(?:talkId|talk_id|id)["']?\s*[=:]\s*["']?(\d{5,7})["']?/gi);
                        if (talkIdMatches) {
                            talkIdMatches.forEach(function(m) {
                                var id = m.match(/(\d{5,7})/);
                                if (id) apiData.ids.push(id[1]);
                            });
                        }
                        // Look for URL patterns
                        var urlMatches = content.match(/["']((?:\/events\/[^"']+\/talks\/\d+)|(?:\/talks\/\d+))["']/g);
                        if (urlMatches) {
                            urlMatches.forEach(function(m) {
                                apiData.links.push(m.replace(/["']/g, ''));
                            });
                        }
                    }
                });
                
                // Check data attributes on all elements
                var allElements = document.querySelectorAll('*');
                allElements.forEach(function(el) {
                    for (var attr of el.attributes) {
                        if (attr.value && attr.value.match(/talks\/\d+/)) {
                            apiData.links.push(attr.value);
                        }
                        if (attr.name.toLowerCase().includes('id') && attr.value.match(/^\d{5,7}$/)) {
                            apiData.ids.push(attr.value);
                        }
                    }
                });
                
                return apiData;
            """)
            
            # Process found links
            if api_patterns and 'links' in api_patterns:
                for link in api_patterns['links']:
                    if link:
                        full_url = urljoin(base_url, link)
                        api_links.add(full_url)
            
            # Construct URLs from IDs
            if api_patterns and 'ids' in api_patterns:
                path_parts = parsed_url.path.rstrip('/').split('/')
                event_path = '/'.join(path_parts)
                
                for talk_id in set(api_patterns['ids']):
                    # Try different URL patterns
                    talk_url = f"{base_domain}{event_path}/talks/{talk_id}"
                    api_links.add(talk_url)
            
            if api_links:
                print(f"   Found {len(api_links)} API-based links")
            
        except Exception as e:
            print(f"⚠️ Error extracting API links: {str(e)}")
        
        return api_links
    
    def _scroll_page_fully(self):
        """Scroll through the entire page to trigger lazy loading"""
        try:
            # Get initial page height
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            
            while True:
                # Scroll down in increments
                for i in range(0, last_height, 300):
                    self.driver.execute_script(f"window.scrollTo(0, {i});")
                    time.sleep(0.2)
                
                # Wait for content to load
                time.sleep(1)
                
                # Calculate new scroll height
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                
                if new_height == last_height:
                    break
                last_height = new_height
            
            # Scroll back to top
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(0.5)
            
        except Exception as e:
            print(f"⚠️ Error during scrolling: {str(e)}")
    
    def _extract_embedded_urls(self, page_source, base_url):
        """Extract URLs embedded in JavaScript, data attributes, and HTML"""
        import re
        embedded_links = set()
        
        # Patterns to find URLs - especially for talks, events, recordings
        url_patterns = [
            # Full URLs
            r'https?://[^\s"\'<>\]\)]+(?:/talks/\d+)',
            r'https?://[^\s"\'<>\]\)]+(?:/events/[^\s"\'<>\]\)/]+/talks/\d+)',
            # Relative URLs with talks
            r'["\'](/events/[^"\']+/talks/\d+)["\']',
            r'["\'](/talks/\d+)["\']',
            # Data attributes
            r'data-[a-z-]+=["\']([^"\']*(?:talks|recording|video)[^"\']*)["\']',
            # href patterns
            r'href=["\']([^"\']*(?:/talks/\d+|/recording|/video)[^"\']*)["\']',
            # JSON embedded URLs
            r'"url"\s*:\s*"([^"]*(?:talks|events)[^"]*)"',
            r'"link"\s*:\s*"([^"]*(?:talks|events)[^"]*)"',
            r'"href"\s*:\s*"([^"]*(?:talks|events)[^"]*)"',
            r'"path"\s*:\s*"([^"]*(?:talks|events)[^"]*)"',
            # React/Vue router paths
            r'to=["\']([^"\']*(?:/talks/\d+)[^"\']*)["\']',
            r'path:\s*["\']([^"\']*(?:/talks/\d+)[^"\']*)["\']',
        ]
        
        for pattern in url_patterns:
            matches = re.findall(pattern, page_source, re.IGNORECASE)
            for match in matches:
                if match:
                    url = match.strip()
                    if url.startswith('http'):
                        embedded_links.add(url)
                    elif url.startswith('/'):
                        embedded_links.add(urljoin(base_url, url))
        
        # Also look for numeric IDs that might be talk IDs near "talk" or "recording" keywords
        talk_id_pattern = r'(?:talk|recording|video)[^\d]*(\d{5,7})'
        talk_ids = re.findall(talk_id_pattern, page_source, re.IGNORECASE)
        
        # Try to construct talk URLs from IDs
        parsed_base = urlparse(base_url)
        base_path = parsed_base.path.rstrip('/')
        
        for talk_id in set(talk_ids):
            # Construct potential talk URL
            talk_url = f"{parsed_base.scheme}://{parsed_base.netloc}{base_path}/talks/{talk_id}"
            embedded_links.add(talk_url)
        
        if embedded_links:
            print(f"   Found {len(embedded_links)} embedded URLs")
        
        return embedded_links
    
    def save_results(self, static_links, dynamic_links, filename="extracted_links.json"):
        """Save results to a JSON file"""
        results = {
            "static_links": list(static_links) if static_links else [],
            "dynamic_links": list(dynamic_links) if dynamic_links else [],
            "total_static": len(static_links) if static_links else 0,
            "total_dynamic": len(dynamic_links) if dynamic_links else 0
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Results saved to {filename}")
    
    def close(self):
        """Close the WebDriver"""
        if self.driver:
            self.driver.quit()

def main():
    print("🔗 Web Link Extractor with EPAM SSO Support")
    print("=" * 50)
    
    extractor = WebLinkExtractor()
    
    try:
        while True:
            # Get URL from user
            url = input("\n🌐 Enter the URL to analyze (or 'quit' to exit): ").strip()
            
            if url.lower() in ['quit', 'exit', 'q']:
                break
            
            if not url:
                print("❌ Please enter a valid URL")
                continue
            
            # Add protocol if missing
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            # Extract links
            static_links, dynamic_links = extractor.extract_all_links(url)
            
            if static_links is not None or dynamic_links is not None:
                print("\n" + "=" * 50)
                print("📊 RESULTS")
                print("=" * 50)
                
                # Display static links
                if static_links:
                    print(f"\n📄 STATIC LINKS ({len(static_links)} found):")
                    print("-" * 30)
                    for i, link in enumerate(sorted(static_links), 1):
                        print(f"{i:3d}. {link}")
                else:
                    print("\n📄 STATIC LINKS: None found")
                
                # Display dynamic links
                if dynamic_links:
                    print(f"\n⚡ DYNAMIC LINKS ({len(dynamic_links)} found):")
                    print("-" * 30)
                    for i, link in enumerate(sorted(dynamic_links), 1):
                        print(f"{i:3d}. {link}")
                else:
                    print("\n⚡ DYNAMIC LINKS: None found")
                
                # Ask if user wants to save results
                save_choice = input("\n💾 Save results to file? (y/n): ").strip().lower()
                if save_choice in ['y', 'yes']:
                    filename = input("📁 Enter filename (press Enter for 'extracted_links.json'): ").strip()
                    if not filename:
                        filename = "extracted_links.json"
                    extractor.save_results(static_links, dynamic_links, filename)
            
            else:
                print("❌ Failed to extract links from the URL")
            
            # Ask if user wants to analyze another URL
            continue_choice = input("\n🔄 Analyze another URL? (y/n): ").strip().lower()
            if continue_choice not in ['y', 'yes']:
                break
    
    except KeyboardInterrupt:
        print("\n\n⏹️ Process interrupted by user")
    
    except Exception as e:
        print(f"\n❌ Unexpected error: {str(e)}")
    
    finally:
        print("\n🔒 Closing browser...")
        extractor.close()
        print("✅ Done!")

if __name__ == "__main__":
    main()