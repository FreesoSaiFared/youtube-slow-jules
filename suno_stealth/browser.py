"""
Stealth Browser Configuration
Configures Playwright with anti-detection measures
"""

import asyncio
import random
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright

logger = logging.getLogger(__name__)


class StealthBrowser:
    """
    Stealth browser wrapper with anti-detection capabilities.
    Implements multiple evasion techniques to bypass Cloudflare and bot detection.
    """

    # Realistic user agents for rotation
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    ]

    # Realistic viewport sizes
    VIEWPORTS = [
        {"width": 1920, "height": 1080},
        {"width": 1366, "height": 768},
        {"width": 1440, "height": 900},
        {"width": 1536, "height": 864},
        {"width": 1280, "height": 720},
    ]

    def __init__(
        self,
        headless: bool = False,
        user_data_dir: Optional[str] = None,
        proxy: Optional[Dict[str, str]] = None,
        locale: str = "en-US",
        timezone: str = "America/New_York",
    ):
        """
        Initialize stealth browser.

        Args:
            headless: Run browser in headless mode
            user_data_dir: Directory for persistent user data (cookies, localStorage)
            proxy: Proxy configuration {"server": "...", "username": "...", "password": "..."}
            locale: Browser locale
            timezone: Browser timezone
        """
        self.headless = headless
        self.user_data_dir = user_data_dir
        self.proxy = proxy
        self.locale = locale
        self.timezone = timezone

        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

        self.user_agent = random.choice(self.USER_AGENTS)
        self.viewport = random.choice(self.VIEWPORTS)

    async def start(self) -> None:
        """Initialize and start the browser with stealth configuration."""
        logger.info("Initializing stealth browser...")
        self.playwright = await async_playwright().start()

        launch_options = {
            "headless": self.headless,
            "args": self._get_launch_args(),
        }

        if self.user_data_dir:
            launch_options["user_data_dir"] = self.user_data_dir

        # Launch browser
        self.browser = await self.playwright.chromium.launch(**launch_options)

        # Create context with anti-detection settings
        context_options = {
            "viewport": self.viewport,
            "user_agent": self.user_agent,
            "locale": self.locale,
            "timezone_id": self.timezone,
            "permissions": ["geolocation", "notifications"],
            "java_script_enabled": True,
            "ignore_https_errors": True,
        }

        if self.proxy:
            context_options["proxy"] = self.proxy

        self.context = await self.browser.new_context(**context_options)

        # Inject stealth scripts
        await self._inject_stealth_scripts()

        # Create default page
        self.page = await self.context.new_page()
        await self._setup_page_stealth()

        logger.info(f"Browser started with UA: {self.user_agent[:50]}...")

    def _get_launch_args(self) -> list:
        """Get browser launch arguments for stealth."""
        return [
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "--disable-extensions",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-web-security",
            "--disable-features=IsolateOrigins,site-per-process",
            "--disable-site-isolation-trials",
            "--start-maximized",
            "--disable-infobars",
            "--window-position=0,0",
            f"--window-size={self.viewport['width']},{self.viewport['height']}",
        ]

    async def _inject_stealth_scripts(self) -> None:
        """Inject JavaScript to mask automation indicators."""
        stealth_scripts = [
            # Hide webdriver property
            """
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            """,
            # Fake plugins
            """
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            """,
            # Fake languages
            """
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
            """,
            # Override chrome object
            """
            window.chrome = {
                runtime: {}
            };
            """,
            # Fake permissions
            """
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
            """,
        ]

        for script in stealth_scripts:
            await self.context.add_init_script(script)

    async def _setup_page_stealth(self) -> None:
        """Setup page-level stealth measures."""
        # Override navigator.platform
        await self.page.evaluate("""
            Object.defineProperty(navigator, 'platform', {
                get: () => 'Win32'
            });
        """)

        # Add random mouse movement simulation
        await self.page.add_init_script("""
            // Simulate human-like mouse behavior
            window.addEventListener('mousemove', (e) => {
                window.lastMouseMove = Date.now();
            });
        """)

    async def human_type(self, selector: str, text: str, delay_min: int = 50, delay_max: int = 150) -> None:
        """
        Type text with human-like delays between keystrokes.

        Args:
            selector: CSS selector for input element
            text: Text to type
            delay_min: Minimum delay between keystrokes (ms)
            delay_max: Maximum delay between keystrokes (ms)
        """
        element = await self.page.wait_for_selector(selector, state="visible")
        await element.click()

        for char in text:
            delay = random.randint(delay_min, delay_max)
            await self.page.keyboard.type(char, delay=delay)
            # Random pauses
            if random.random() < 0.1:
                await asyncio.sleep(random.uniform(0.1, 0.3))

        logger.debug(f"Typed text into {selector}: {text[:30]}...")

    async def human_click(self, selector: str, timeout: int = 30000) -> None:
        """
        Click element with human-like behavior.

        Args:
            selector: CSS selector for element
            timeout: Maximum time to wait for element
        """
        # Wait for element to be visible and stable
        await self.page.wait_for_selector(selector, state="visible", timeout=timeout)

        # Random small delay before click
        await asyncio.sleep(random.uniform(0.1, 0.5))

        # Move mouse to element first
        element = await self.page.query_selector(selector)
        if element:
            box = await element.bounding_box()
            if box:
                # Add some randomness to click position
                x = box["x"] + box["width"] / 2 + random.uniform(-5, 5)
                y = box["y"] + box["height"] / 2 + random.uniform(-5, 5)
                await self.page.mouse.move(x, y)
                await asyncio.sleep(random.uniform(0.05, 0.15))

        await self.page.click(selector)
        logger.debug(f"Clicked element: {selector}")

    async def random_scroll(self, amount: Optional[int] = None) -> None:
        """
        Scroll page with human-like behavior.

        Args:
            amount: Pixels to scroll (random if not specified)
        """
        if amount is None:
            amount = random.randint(100, 500)

        await self.page.evaluate(f"window.scrollBy(0, {amount})")
        await asyncio.sleep(random.uniform(0.3, 0.8))
        logger.debug(f"Scrolled {amount}px")

    async def wait_for_load(self, timeout: int = 30000) -> None:
        """
        Wait for page to fully load.

        Args:
            timeout: Maximum wait time in milliseconds
        """
        await self.page.wait_for_load_state("networkidle", timeout=timeout)
        await asyncio.sleep(random.uniform(0.5, 1.5))

    async def save_cookies(self, path: str) -> None:
        """Save cookies to file for session persistence."""
        cookies = await self.context.cookies()
        import json
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            json.dump(cookies, f, indent=2)
        logger.info(f"Saved {len(cookies)} cookies to {path}")

    async def load_cookies(self, path: str) -> None:
        """Load cookies from file."""
        import json
        if Path(path).exists():
            with open(path, "r") as f:
                cookies = json.load(f)
            await self.context.add_cookies(cookies)
            logger.info(f"Loaded {len(cookies)} cookies from {path}")
        else:
            logger.warning(f"Cookie file not found: {path}")

    async def screenshot(self, path: str, full_page: bool = False) -> None:
        """Take screenshot of current page."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        await self.page.screenshot(path=path, full_page=full_page)
        logger.info(f"Screenshot saved to {path}")

    async def close(self) -> None:
        """Close browser and cleanup resources."""
        if self.page:
            await self.page.close()
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info("Browser closed")

    async def __aenter__(self):
        """Async context manager entry."""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
