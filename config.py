# config.py
EPAM_DOMAINS = [
    'epam.com',
    'epam-group.com', 
    'epam.by',
    'epam.ru',
    'epam.ua',
    'epam.kz'
]

CHROME_OPTIONS = [
    "--disable-blink-features=AutomationControlled",
    "--disable-web-security",
    "--allow-running-insecure-content",
    "--disable-extensions",
    "--ignore-certificate-errors",
    "--ignore-ssl-errors"
]

# Timeout settings
SSO_TIMEOUT = 300  # 5 minutes
PAGE_LOAD_TIMEOUT = 30  # 30 seconds
ELEMENT_WAIT_TIMEOUT = 10  # 10 seconds

# Dynamic link extraction settings
MAX_CLICKABLE_ELEMENTS = 20
CLICK_DELAY = 2  # seconds between clicks