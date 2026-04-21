# 🔗 Web Link Extractor

A powerful Python-based web scraping tool that extracts both static and dynamic links from web pages. It can handle JavaScript-rendered content, click simulation for dynamic buttons (like "Watch Recording"), and supports manual authentication for protected content.

## ✨ Features

- **Static Link Extraction**: Extracts all `<a>`, `<link>`, and `<area>` tags with href attributes
- **Dynamic Link Extraction**: Simulates button clicks to capture dynamically generated URLs
- **Authentication Support**: Pause for manual login on protected pages
- **EPAM SSO Support**: Built-in handling for EPAM corporate SSO authentication
- **Multi-Browser Support**: Works with Microsoft Edge (preferred) or Google Chrome
- **Smart Scrolling**: Automatically scrolls pages to load lazy-loaded content
- **"Watch Recording" Button Detection**: Specifically targets recording/video buttons
- **JSON Export**: Saves results to a structured JSON file

## 📋 Prerequisites

- **Python 3.8+** installed on your system
- **Microsoft Edge** or **Google Chrome** browser installed
- **Internet connection** for accessing web pages

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/link-generator.git
cd link-generator
```

### 2. Create Virtual Environment (Optional but Recommended)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install selenium beautifulsoup4 requests
```

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| `selenium` | Browser automation and web scraping |
| `beautifulsoup4` | HTML parsing for static links |
| `requests` | HTTP requests (utility) |

> **Note**: The script uses Selenium 4.6+ built-in driver management, so you don't need to manually download WebDriver executables.

## 🎯 Usage

### Running the Script

```bash
python script.py
```

### Step-by-Step Guide

1. **Start the script**:
   ```
   🔗 Web Link Extractor with EPAM SSO Support
   ==================================================
   ✅ Found Edge at: C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe
   ✅ Edge WebDriver initialized successfully
   ```

2. **Enter URL to analyze**:
   ```
   🌐 Enter the URL to analyze (or 'quit' to exit): https://example.com/events/my-event
   ```

3. **Authentication prompt** (if needed):
   ```
   🔐 Does this page require login to see all content? (y/n): y
   ```
   
   If you select `y`:
   - Go to the browser window that opened
   - Complete your login manually
   - Return to terminal and press Enter

4. **Wait for extraction**:
   ```
   📜 Scrolling page to load all content...
   📄 Extracting static links...
   🔎 Extracting embedded URLs from page source...
   ⚡ Extracting dynamic links (click simulation)...
   🎬 Looking for 'Watch Recording' buttons...
   ```

5. **View results**:
   ```
   📊 RESULTS
   ==================================================
   📄 STATIC LINKS (25 found):
   ------------------------------
     1. https://example.com/about
     2. https://example.com/events
     ...
   
   ⚡ DYNAMIC LINKS (5 found):
   ------------------------------
     1. https://example.com/events/my-event/talks/12345
     ...
   ```

6. **Save results**:
   ```
   💾 Save results to file? (y/n): y
   📁 Enter filename (press Enter for 'extracted_links.json'): 
   💾 Results saved to extracted_links.json
   ```

## 📄 Output Format

Results are saved in JSON format:

```json
{
  "static_links": [
    "https://example.com/about",
    "https://example.com/events",
    "https://example.com/login"
  ],
  "dynamic_links": [
    "https://example.com/events/my-event/talks/12345",
    "https://example.com/videos/67890"
  ],
  "total_static": 3,
  "total_dynamic": 2
}
```

## 🔧 How It Works

### Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Web Link Extractor                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. Browser Initialization                                   │
│     ├── Try Edge browser (preferred for Windows)            │
│     └── Fallback to Chrome if Edge unavailable              │
│                                                              │
│  2. Page Loading                                             │
│     ├── Navigate to URL                                      │
│     ├── Optional: Manual authentication                      │
│     └── Scroll page to load lazy content                    │
│                                                              │
│  3. Static Link Extraction (BeautifulSoup)                  │
│     ├── Parse HTML source                                    │
│     ├── Find <a>, <link>, <area> tags                       │
│     └── Extract href attributes                              │
│                                                              │
│  4. Embedded URL Extraction (Regex)                         │
│     ├── Search page source for URL patterns                 │
│     ├── Find /talks/, /events/, /videos/ paths              │
│     └── Extract IDs and construct URLs                       │
│                                                              │
│  5. Dynamic Link Extraction (Selenium)                      │
│     ├── Find "Watch Recording" buttons                       │
│     ├── Click buttons and monitor URL changes               │
│     ├── Handle new tabs/windows                              │
│     └── Navigate back and continue                           │
│                                                              │
│  6. API Link Extraction (JavaScript)                        │
│     ├── Search window.__NEXT_DATA__ (Next.js)               │
│     ├── Search window.__NUXT__ (Nuxt.js)                    │
│     └── Extract URLs from JavaScript state                   │
│                                                              │
│  7. Results                                                  │
│     └── Save to JSON file                                    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Extraction Methods

#### 1. Static Links
Uses BeautifulSoup to parse the HTML and extract links from:
- `<a href="...">` - Anchor tags
- `<link href="...">` - Stylesheet/resource links
- `<area href="...">` - Image map links

#### 2. Embedded URLs
Uses regex patterns to find URLs embedded in:
- JavaScript code
- JSON data in script tags
- Data attributes

#### 3. Dynamic Links (Click Simulation)
For buttons like "Watch Recording" that generate URLs via JavaScript:
1. Finds buttons by class (`.watch-recording`) or text content
2. Clicks the button using Selenium
3. Monitors for URL changes or new tabs
4. Captures the resulting URL
5. Navigates back and continues

#### 4. API-based Links
Extracts URLs from JavaScript framework data stores:
- Next.js: `window.__NEXT_DATA__`
- Nuxt.js: `window.__NUXT__`
- React/Vue state objects

## ⚙️ Configuration

### Browser Options

The script configures browsers with these options for better compatibility:

```python
--disable-blink-features=AutomationControlled  # Avoid bot detection
--ignore-certificate-errors                     # Handle SSL issues
--ignore-ssl-errors                             # Corporate network compatibility
--disable-extensions                            # Cleaner environment
```

### Supported Browsers

| Browser | Detection Path |
|---------|---------------|
| Edge | `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe` |
| Chrome | `C:\Program Files\Google\Chrome\Application\chrome.exe` |

## 🔐 Authentication

### For Public Pages
Simply answer `n` when asked about login - the script will proceed immediately.

### For Protected Pages
1. Answer `y` when asked about login
2. The browser window will be waiting
3. Manually log in through the browser
4. Complete any 2FA/MFA if required
5. Wait for the page to fully load
6. Return to terminal and press Enter

### For EPAM Corporate Pages
The script automatically detects EPAM URLs and handles SSO:
- Waits for SSO redirect
- Prompts for authentication completion
- Continues after successful login

## 🐛 Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| "Cannot find Chrome/Edge binary" | Install Edge or Chrome browser |
| "Could not reach host" | Check internet connection |
| Button not found after login | Ensure page is fully loaded before pressing Enter |
| No dynamic links captured | Try increasing wait time in script |

### Debug Mode

The script includes debug output showing:
- All buttons found on the page
- Button text and class attributes
- Which selectors matched

## 📝 Example Use Cases

1. **Extract all video/recording links from an event page**
2. **Gather resource links from documentation sites**
3. **Audit links on a website for broken link checking**
4. **Extract API endpoints from single-page applications**

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This tool is intended for legitimate purposes such as:
- Personal use on your own websites
- Authorized testing and auditing
- Research with proper permissions

Always respect website terms of service and robots.txt directives. Do not use this tool for unauthorized scraping or any malicious purposes.

---

**Made with ❤️ for efficient web link extraction**
