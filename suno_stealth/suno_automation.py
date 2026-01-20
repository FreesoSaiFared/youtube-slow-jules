"""
Suno Automation Module
Core automation logic for Suno.com operations
"""

import asyncio
import logging
import random
from pathlib import Path
from typing import Optional, List, Dict, Any
from playwright.async_api import Page, Locator

from .browser import StealthBrowser
from .config import Config
from .utils import (
    sanitize_filename,
    generate_timestamp,
    random_delay,
    retry_async,
    extract_song_id,
    ensure_directory,
    SongMetadata,
    RateLimiter,
)

logger = logging.getLogger(__name__)


class SunoAutomation:
    """
    Main automation class for Suno.com.
    Handles login, song generation, and download operations.
    """

    # Selectors - Update these based on actual Suno DOM structure
    SELECTORS = {
        # Login selectors
        "login_button": "button:has-text('Log in'), a:has-text('Log in')",
        "email_input": "input[type='email'], input[name='email'], input[placeholder*='email']",
        "password_input": "input[type='password'], input[name='password']",
        "submit_login": "button[type='submit'], button:has-text('Log in'), button:has-text('Sign in')",
        "google_oauth_button": "button:has-text('Google'), button:has-text('Continue with Google')",

        # Create page selectors
        "create_tab": "a:has-text('Create'), button:has-text('Create'), [data-testid='create-tab']",
        "prompt_input": "textarea[placeholder*='describe'], textarea[placeholder*='prompt'], textarea[aria-label*='prompt']",
        "lyrics_input": "textarea[placeholder*='lyrics'], textarea[aria-label*='lyrics']",
        "style_input": "input[placeholder*='style'], input[placeholder*='genre']",
        "generate_button": "button:has-text('Generate'), button:has-text('Create'), button[aria-label*='generate']",
        "custom_mode_button": "button:has-text('Custom'), button:has-text('Custom Mode')",

        # Song list selectors
        "song_card": "[data-testid*='song'], .song-card, [class*='song-item']",
        "song_title": ".song-title, h3, [class*='title']",
        "download_button": "button:has-text('Download'), button[aria-label*='download'], [class*='download']",
        "play_button": "button:has-text('Play'), button[aria-label*='play']",

        # Loading indicators
        "loading": ".loading, [class*='loading'], [class*='spinner']",
        "generating": "[class*='generating'], [data-state*='generating']",
    }

    def __init__(self, config: Config, browser: Optional[StealthBrowser] = None):
        """
        Initialize Suno automation.

        Args:
            config: Configuration instance
            browser: StealthBrowser instance (creates new if not provided)
        """
        self.config = config
        self.browser = browser
        self._owned_browser = browser is None
        self.rate_limiter = RateLimiter(calls_per_minute=30)
        self.is_logged_in = False

    async def start(self) -> None:
        """Start the browser if not already running."""
        if self._owned_browser:
            self.browser = StealthBrowser(
                headless=self.config.get("browser.headless", False),
                user_data_dir=self.config.get("browser.user_data_dir"),
                proxy=self.config.get("browser.proxy"),
                locale=self.config.get("browser.locale"),
                timezone=self.config.get("browser.timezone"),
            )
            await self.browser.start()

        # Load saved cookies if available
        cookie_file = self.config.get("browser.cookie_file")
        if cookie_file:
            await self.browser.load_cookies(cookie_file)

    async def stop(self) -> None:
        """Stop the browser if we own it."""
        if self._owned_browser and self.browser:
            await self.browser.close()

    async def navigate_to(self, url: str) -> None:
        """
        Navigate to URL with stealth behavior.

        Args:
            url: URL to navigate to
        """
        logger.info(f"Navigating to {url}")
        await self.browser.page.goto(url, wait_until="domcontentloaded")
        await self.browser.wait_for_load()
        await asyncio.sleep(random.uniform(1, 2))

    async def login(self, email: Optional[str] = None, password: Optional[str] = None) -> bool:
        """
        Login to Suno account.

        Args:
            email: Email address (uses config if not provided)
            password: Password (uses config if not provided)

        Returns:
            True if login successful, False otherwise
        """
        email = email or self.config.get("credentials.email")
        password = password or self.config.get("credentials.password")

        if not email or not password:
            logger.error("Email and password required for login")
            return False

        try:
            await self.navigate_to(self.config.get("suno.login_url"))
            await asyncio.sleep(random.uniform(1, 2))

            # Click login button
            await self.browser.human_click(self.SELECTORS["login_button"])
            await asyncio.sleep(random.uniform(0.5, 1))

            # Enter email
            await self.browser.human_type(self.SELECTORS["email_input"], email)
            await asyncio.sleep(random.uniform(0.3, 0.7))

            # Enter password
            await self.browser.human_type(self.SELECTORS["password_input"], password)
            await asyncio.sleep(random.uniform(0.3, 0.7))

            # Submit login
            await self.browser.human_click(self.SELECTORS["submit_login"])

            # Wait for login to complete
            await asyncio.sleep(random.uniform(3, 5))

            # Check if login successful (look for create button or user menu)
            is_logged_in = await self._check_login_status()

            if is_logged_in:
                self.is_logged_in = True
                logger.info("Login successful")

                # Save cookies for session persistence
                cookie_file = self.config.get("browser.cookie_file", "./suno_cookies.json")
                await self.browser.save_cookies(cookie_file)
            else:
                logger.warning("Login may have failed - verify manually")

            return is_logged_in

        except Exception as e:
            logger.error(f"Login error: {e}")
            return False

    async def login_with_google(self) -> bool:
        """
        Login using Google OAuth.

        Returns:
            True if login successful, False otherwise
        """
        try:
            await self.navigate_to(self.config.get("suno.login_url"))
            await asyncio.sleep(random.uniform(1, 2))

            # Click Google OAuth button
            await self.browser.human_click(self.SELECTORS["google_oauth_button"])

            # Note: Google OAuth requires manual interaction or 2FA handling
            # This is a placeholder for OAuth flow
            logger.warning("Google OAuth requires manual 2FA interaction")
            logger.info("Please complete the Google OAuth flow manually")

            # Wait for user to complete OAuth (timeout after 5 minutes)
            await asyncio.sleep(300)

            self.is_logged_in = await self._check_login_status()
            return self.is_logged_in

        except Exception as e:
            logger.error(f"Google OAuth error: {e}")
            return False

    async def _check_login_status(self) -> bool:
        """
        Check if currently logged in.

        Returns:
            True if logged in, False otherwise
        """
        try:
            # Look for elements that only appear when logged in
            # This selector should be updated based on actual Suno UI
            create_button = await self.browser.page.query_selector(self.SELECTORS["create_tab"])
            return create_button is not None
        except Exception:
            return False

    async def navigate_to_create(self) -> None:
        """Navigate to the song creation page."""
        await self.navigate_to(self.config.get("suno.create_url"))
        await asyncio.sleep(random.uniform(1, 2))

    async def generate_song(
        self,
        prompt: str,
        lyrics: Optional[str] = None,
        style: Optional[str] = None,
        genre: Optional[str] = None,
        custom_mode: bool = True,
    ) -> Optional[SongMetadata]:
        """
        Generate a song on Suno.

        Args:
            prompt: Song description/prompt
            lyrics: Optional lyrics text
            style: Optional music style
            genre: Optional genre selection
            custom_mode: Use custom mode for more control

        Returns:
            SongMetadata if successful, None otherwise
        """
        if not self.is_logged_in:
            logger.warning("Not logged in, attempting to navigate to create page")
            await self.navigate_to_create()

        try:
            logger.info(f"Generating song with prompt: {prompt[:50]}...")

            # Enable custom mode if requested
            if custom_mode:
                custom_btn = await self.browser.page.query_selector(self.SELECTORS["custom_mode_button"])
                if custom_btn:
                    await self.browser.human_click(self.SELECTORS["custom_mode_button"])
                    await asyncio.sleep(random.uniform(0.5, 1))

            # Enter prompt
            await self.browser.human_type(self.SELECTORS["prompt_input"], prompt)
            await asyncio.sleep(random.uniform(0.3, 0.7))

            # Enter lyrics if provided
            if lyrics:
                lyrics_input = await self.browser.page.query_selector(self.SELECTORS["lyrics_input"])
                if lyrics_input:
                    await self.browser.human_type(self.SELECTORS["lyrics_input"], lyrics)
                    await asyncio.sleep(random.uniform(0.3, 0.7))

            # Enter style if provided
            if style:
                style_input = await self.browser.page.query_selector(self.SELECTORS["style_input"])
                if style_input:
                    await self.browser.human_type(self.SELECTORS["style_input"], style)
                    await asyncio.sleep(random.uniform(0.3, 0.7))

            # Click generate button
            await self.browser.human_click(self.SELECTORS["generate_button"])
            logger.info("Generation started")

            # Wait for generation to complete
            await self._wait_for_generation()

            # Get song metadata
            song_metadata = await self._extract_song_metadata()

            if song_metadata:
                song_metadata.title = prompt[:50] if not song_metadata.title else song_metadata.title
                song_metadata.style = style or song_metadata.style
                logger.info(f"Song generated: {song_metadata.title}")

            return song_metadata

        except Exception as e:
            logger.error(f"Song generation error: {e}")
            return None

    async def _wait_for_generation(self, timeout: int = 300) -> None:
        """
        Wait for song generation to complete.

        Args:
            timeout: Maximum wait time in seconds
        """
        logger.info("Waiting for generation to complete...")
        start_time = asyncio.get_event_loop().time()

        while True:
            elapsed = asyncio.get_event_loop().time() - start_time

            if elapsed > timeout:
                logger.warning(f"Generation timeout after {timeout}s")
                break

            # Check for loading indicators
            loading = await self.browser.page.query_selector(self.SELECTORS["loading"])
            generating = await self.browser.page.query_selector(self.SELECTORS["generating"])

            if not loading and not generating:
                logger.info("Generation appears complete")
                break

            await asyncio.sleep(2)

    async def _extract_song_metadata(self) -> Optional[SongMetadata]:
        """
        Extract metadata from the generated song.

        Returns:
            SongMetadata or None
        """
        try:
            # Get current page URL (may contain song ID)
            page_url = self.browser.page.url
            song_id = extract_song_id(page_url)

            # Try to get song title from page
            title_element = await self.browser.page.query_selector(self.SELECTORS["song_title"])
            title = await title_element.inner_text() if title_element else ""

            return SongMetadata(
                song_id=song_id or generate_timestamp(),
                title=title,
                page_url=page_url,
            )

        except Exception as e:
            logger.error(f"Error extracting metadata: {e}")
            return None

    async def download_song(
        self,
        song_metadata: SongMetadata,
        output_dir: Optional[str] = None,
    ) -> Optional[Path]:
        """
        Download a generated song.

        Args:
            song_metadata: Song metadata
            output_dir: Output directory (uses config if not provided)

        Returns:
            Path to downloaded file or None
        """
        output_dir = output_dir or self.config.get("download.output_dir", "./suno_output")
        ensure_directory(output_dir)

        try:
            logger.info(f"Downloading song: {song_metadata.title}")

            # Navigate to song page if URL available
            if song_metadata.page_url:
                await self.navigate_to(song_metadata.page_url)

            # Find and click download button
            download_button = await self.browser.page.query_selector(self.SELECTORS["download_button"])

            if not download_button:
                logger.warning("Download button not found, trying alternative methods")

                # Try to find any download link
                download_links = await self.browser.page.query_selector_all("a[href*='download'], a[href*='.mp3']")
                if download_links:
                    download_button = download_links[0]

            if download_button:
                # Set up download handler
                async with self.browser.page.expect_download() as download_info:
                    await download_button.click()

                download = await download_info.value

                # Save file
                filename = sanitize_filename(f"{song_metadata.title}_{song_metadata.song_id}.mp3")
                filepath = Path(output_dir) / filename

                await download.save_as(str(filepath))

                logger.info(f"Song downloaded to {filepath}")
                logger.info(f"File size: {download.file_size} bytes")

                # Save metadata alongside
                song_metadata.save_metadata(output_dir)

                return filepath
            else:
                logger.error("Could not find download button or link")
                return None

        except Exception as e:
            logger.error(f"Download error: {e}")
            return None

    async def generate_and_download(
        self,
        prompt: str,
        lyrics: Optional[str] = None,
        style: Optional[str] = None,
        output_dir: Optional[str] = None,
    ) -> Optional[Path]:
        """
        Convenience method to generate and download a song.

        Args:
            prompt: Song description/prompt
            lyrics: Optional lyrics text
            style: Optional music style
            output_dir: Output directory

        Returns:
            Path to downloaded file or None
        """
        song_metadata = await self.generate_song(prompt, lyrics, style)

        if song_metadata:
            return await self.download_song(song_metadata, output_dir)

        return None

    async def batch_generate(
        self,
        prompts: List[str],
        delay_between: float = 5.0,
        output_dir: Optional[str] = None,
    ) -> List[Optional[Path]]:
        """
        Generate multiple songs in batch.

        Args:
            prompts: List of song prompts
            delay_between: Delay between generations (seconds)
            output_dir: Output directory

        Returns:
            List of paths to downloaded files
        """
        results = []

        for i, prompt in enumerate(prompts):
            logger.info(f"Processing song {i + 1}/{len(prompts)}")

            try:
                result = await self.generate_and_download(prompt, output_dir=output_dir)
                results.append(result)

                # Add delay between generations
                if i < len(prompts) - 1:
                    await asyncio.sleep(delay_between)

            except Exception as e:
                logger.error(f"Error processing song {i + 1}: {e}")
                results.append(None)

        return results

    async def take_screenshot(self, filename: str) -> None:
        """
        Take a screenshot of the current page.

        Args:
            filename: Screenshot filename
        """
        screenshot_dir = Path("./screenshots")
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        filepath = screenshot_dir / filename
        await self.browser.screenshot(str(filepath))

    async def __aenter__(self):
        """Async context manager entry."""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.stop()
