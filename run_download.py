import asyncio
import sys
from youtube_slow import YouTubeDownloader

async def main():
    if len(sys.argv) < 2:
        print("Please provide a YouTube URL.")
        return

    url = sys.argv[1]
    downloader = YouTubeDownloader()

    @downloader.on('progress')
    def on_progress(progress):
        print(f"Download progress: {progress * 100:.2f}%")

    @downloader.on('download_complete')
    def on_download_complete(filename):
        print(f"Download complete: {filename}. Starting conversion...")

    @downloader.on('conversion_progress')
    def on_conversion_progress(progress):
        print(f"Conversion progress: {progress * 100:.2f}%")

    @downloader.on('conversion_start')
    def on_conversion_start():
        print("Converting...")

    @downloader.on('conversion_end')
    def on_conversion_end(filepath):
        print(f"Conversion complete! File saved at: {filepath}")

    @downloader.on('error')
    def on_error(error):
        print(f"An error occurred: {error}")

    @downloader.on('playlist_progress')
    def on_playlist_progress(current, total):
        print(f"Processing video {current} of {total}")

    await downloader.process_url(url)

if __name__ == "__main__":
    asyncio.run(main())
