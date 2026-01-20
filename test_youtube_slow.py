import unittest
import os
import asyncio
from youtube_slow import YouTubeDownloader

class TestYouTubeDownloader(unittest.TestCase):

    def test_download_and_slow_single_video(self):
        async def main():
            url = "https://www.youtube.com/watch?v=7Jsl7JahstA"
            output_dir = "output"
            downloader = YouTubeDownloader(output_dir)
            
            # Ensure the output directory exists
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)

            file_path = await downloader.download_and_slow_single_video(url, speed_factor=0.8)

            self.assertTrue(os.path.exists(file_path))
            # We'll need a way to verify the speed change later, 
            # for now, we'll just check if the file is created.
            
            # Clean up the downloaded file
            # os.remove(file_path)

        asyncio.run(main())

if __name__ == '__main__':
    unittest.main()