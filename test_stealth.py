import unittest
import os
import asyncio
from youtube_slow import YouTubeDownloader

class TestStealthDownloader(unittest.TestCase):

    def test_download_with_browser_fallback(self):
        async def main():
            # This is a placeholder for a video that is known to be problematic.
            # We will need to find a real example of such a video.
            url = "https://www.youtube.com/watch?v=xxxxxxxxxxx" 
            output_dir = "J:\\Downloads"
            downloader = YouTubeDownloader(output_dir)

            # We expect the download to fail with yt-dlp and fallback to the browser.
            # For now, we will just call the browser download method directly.
            file_path = await downloader._download_with_browser(url)

            self.assertTrue(os.path.exists(file_path))
            
            # Clean up the downloaded file
            os.remove(file_path)

        asyncio.run(main())

if __name__ == '__main__':
    unittest.main()

