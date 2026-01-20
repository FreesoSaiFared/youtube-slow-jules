"""
Utility Functions
Helper functions for the Suno automation system
"""

import asyncio
import random
import re
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


def sanitize_filename(filename: str, max_length: int = 200) -> str:
    """
    Sanitize filename for safe filesystem usage.

    Args:
        filename: Original filename
        max_length: Maximum filename length

    Returns:
        Sanitized filename
    """
    # Remove invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    # Replace multiple spaces with single space
    filename = re.sub(r'\s+', ' ', filename).strip()
    # Truncate if too long
    if len(filename) > max_length:
        filename = filename[:max_length].rsplit(' ', 1)[0]
    return filename


def generate_timestamp() -> str:
    """Generate current timestamp string."""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def random_delay(min_seconds: float = 0.5, max_seconds: float = 2.0) -> float:
    """
    Generate random delay and sleep.

    Args:
        min_seconds: Minimum delay in seconds
        max_seconds: Maximum delay in seconds

    Returns:
        Actual delay time
    """
    delay = random.uniform(min_seconds, max_seconds)
    return delay


async def retry_async(
    func,
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,),
):
    """
    Retry an async function with exponential backoff.

    Args:
        func: Async function to retry
        max_retries: Maximum number of retries
        delay: Initial delay between retries
        backoff: Multiplier for delay after each retry
        exceptions: Tuple of exceptions to catch

    Returns:
        Result of the function

    Raises:
        Last exception if all retries fail
    """
    last_exception = None
    current_delay = delay

    for attempt in range(max_retries):
        try:
            return await func()
        except exceptions as e:
            last_exception = e
            logger.warning(f"Attempt {attempt + 1}/{max_retries} failed: {e}")

            if attempt < max_retries - 1:
                await asyncio.sleep(current_delay)
                current_delay *= backoff

    logger.error(f"All {max_retries} attempts failed")
    raise last_exception


def extract_song_id(url: str) -> Optional[str]:
    """
    Extract song ID from Suno URL.

    Args:
        url: Suno song URL

    Returns:
        Song ID or None
    """
    # Pattern: https://suno.com/song/[song-id]
    match = re.search(r'/song/([a-zA-Z0-9-]+)', url)
    return match.group(1) if match else None


def parse_lyrics(text: str) -> List[str]:
    """
    Parse lyrics text into sections.

    Args:
        text: Raw lyrics text

    Returns:
        List of lyric sections
    """
    # Split by common section markers
    sections = re.split(r'\n\s*(\[.*?\]|\{.*?\}|Verse|Chorus|Bridge|Outro)', text)
    return [s.strip() for s in sections if s.strip()]


def ensure_directory(path: str) -> Path:
    """
    Ensure directory exists, create if not.

    Args:
        path: Directory path

    Returns:
        Path object
    """
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path


def get_file_size(file_path: str) -> Optional[int]:
    """
    Get file size in bytes.

    Args:
        file_path: Path to file

    Returns:
        File size in bytes or None
    """
    try:
        return Path(file_path).stat().st_size
    except (OSError, FileNotFoundError):
        return None


def format_bytes(bytes_size: int) -> str:
    """
    Format bytes to human-readable string.

    Args:
        bytes_size: Size in bytes

    Returns:
        Formatted string (e.g., "1.5 MB")
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.2f} TB"


class RateLimiter:
    """Simple rate limiter to avoid triggering anti-bot measures."""

    def __init__(self, calls_per_minute: int = 30):
        """
        Initialize rate limiter.

        Args:
            calls_per_minute: Maximum calls per minute
        """
        self.min_interval = 60.0 / calls_per_minute
        self.last_call = 0.0

    async def acquire(self) -> None:
        """Wait if necessary to respect rate limit."""
        current_time = asyncio.get_event_loop().time()
        time_since_last = current_time - self.last_call

        if time_since_last < self.min_interval:
            wait_time = self.min_interval - time_since_last
            logger.debug(f"Rate limiting: waiting {wait_time:.2f}s")
            await asyncio.sleep(wait_time)

        self.last_call = asyncio.get_event_loop().time()


class SongMetadata:
    """Container for song metadata."""

    def __init__(
        self,
        song_id: str,
        title: str = "",
        artist: str = "",
        style: str = "",
        lyrics: str = "",
        duration: int = 0,
        download_url: str = "",
        page_url: str = "",
    ):
        self.song_id = song_id
        self.title = title
        self.artist = artist
        self.style = style
        self.lyrics = lyrics
        self.duration = duration
        self.download_url = download_url
        self.page_url = page_url
        self.created_at = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "song_id": self.song_id,
            "title": self.title,
            "artist": self.artist,
            "style": self.style,
            "lyrics": self.lyrics,
            "duration": self.duration,
            "download_url": self.download_url,
            "page_url": self.page_url,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SongMetadata":
        """Create from dictionary."""
        return cls(
            song_id=data.get("song_id", ""),
            title=data.get("title", ""),
            artist=data.get("artist", ""),
            style=data.get("style", ""),
            lyrics=data.get("lyrics", ""),
            duration=data.get("duration", 0),
            download_url=data.get("download_url", ""),
            page_url=data.get("page_url", ""),
        )

    def save_metadata(self, output_dir: str) -> Path:
        """
        Save metadata to JSON file.

        Args:
            output_dir: Directory to save metadata

        Returns:
            Path to saved file
        """
        import json

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        filename = sanitize_filename(f"{self.title}_{self.song_id}.json")
        filepath = output_dir / filename

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)

        logger.info(f"Saved metadata to {filepath}")
        return filepath
