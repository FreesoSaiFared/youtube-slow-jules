import asyncio
from youtube_slow import YouTubeDownloader
import os

async def main():
    downloader = YouTubeDownloader()
    
    # Mock the event handlers
    downloader.on('progress', lambda progress: print(f"Download Progress: {progress * 100:.2f}%"))
    downloader.on('download_complete', lambda filename: print(f"Download Complete: {filename}"))
    downloader.on('conversion_start', lambda: print("Conversion Started"))
    downloader.on('conversion_progress', lambda progress: print(f"Conversion Progress: {progress * 100:.2f}%"))
    downloader.on('conversion_end', lambda filepath: print(f"Conversion Complete: {filepath}"))
    downloader.on('error', lambda error: print(f"Error: {error}"))
    downloader.on('playlist_progress', lambda current, total: print(f"Playlist Progress: {current}/{total}"))

    # Test with a search query
    await downloader.process_url("fun lovin criminals the fun lovin criminal")

if __name__ == "__main__":
    asyncio.run(main())
