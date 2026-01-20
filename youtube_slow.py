import os
import asyncio
import yt_dlp
from pydub import AudioSegment
from pyee.asyncio import EventEmitter as AsyncIOEventEmitter
from playwright.async_api import async_playwright
import aiohttp

class YouTubeDownloader(AsyncIOEventEmitter):
    def __init__(self, output_dir="output"):
        super().__init__()
        self.output_dir = output_dir
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    async def process_url(self, url, speed_factor=0.8):
        # If the url is not a url, assume it's a search query
        if not url.startswith('http://') and not url.startswith('https://'):
            url = f"ytsearch:{url}"
            
        if 'playlist?list=' in url:
            await self.download_playlist(url, speed_factor)
        elif '/channel/' in url or '/@' in url:
            await self.download_channel(url, speed_factor)
        else:
            await self.download_and_slow_single_video(url, speed_factor)

    async def download_videos(self, url, speed_factor, ydl_opts):
        loop = asyncio.get_event_loop()
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info_dict = await loop.run_in_executor(None, lambda: ydl.extract_info(url, download=False))
            
            if 'entries' in info_dict:
                videos = info_dict['entries']
                total_videos = len(videos)
                for i, video in enumerate(videos):
                    self.emit('playlist_progress', i + 1, total_videos)
                    if video:
                        video_url = video.get('url')
                        if not video_url: # if url is not directly available, construct it
                             video_url = f"https://www.youtube.com/watch?v={video['id']}"
                        await self.download_and_slow_single_video(video_url, speed_factor)

    async def download_playlist(self, url, speed_factor=0.8):
        ydl_opts = {
            'extract_flat': 'in_playlist',
            'quiet': True,
        }
        await self.download_videos(url, speed_factor, ydl_opts)

    async def download_channel(self, url, speed_factor=0.8):
        ydl_opts = {
            'extract_flat': True,
            'quiet': True,
        }
        await self.download_videos(url, speed_factor, ydl_opts)
        
    async def _download_with_browser(self, url):
        audio_url_found = asyncio.Event()
        audio_url = None
        video_title = "audio"

        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page()

            async def handle_response(response):
                nonlocal audio_url
                if "googlevideo.com" in response.url and "audio/" in response.headers.get("content-type", ""):
                    audio_url = response.url
                    audio_url_found.set()

            page.on("response", handle_response)

            try:
                await page.goto(url, wait_until="networkidle", timeout=30000)
                video_title = await page.title()
                await asyncio.wait_for(audio_url_found.wait(), timeout=10)
            except asyncio.TimeoutError:
                self.emit('error', "Could not find audio URL within the time limit.")
                await browser.close()
                return None
            
            if audio_url:
                self.emit('progress', 0.5) # Placeholder for download progress
                filepath = os.path.join(self.output_dir, f"{video_title}.mp3")
                
                async with aiohttp.ClientSession() as session:
                    async with session.get(audio_url) as resp:
                        if resp.status == 200:
                            with open(filepath, 'wb') as f:
                                while True:
                                    chunk = await resp.content.read(1024)
                                    if not chunk:
                                        break
                                    f.write(chunk)
                            self.emit('progress', 1.0)
                            await browser.close()
                            return filepath
                        else:
                            self.emit('error', f"Failed to download audio file. Status: {resp.status}")
                            await browser.close()
                            return None
            else:
                self.emit('error', "Could not find audio URL.")
                await browser.close()
                return None

    async def download_and_slow_single_video(self, url, speed_factor=0.8):
        loop = asyncio.get_event_loop()

        def progress_hook(d):
            if d['status'] == 'downloading':
                total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate')
                downloaded_bytes = d.get('downloaded_bytes')
                if total_bytes and downloaded_bytes:
                    progress = downloaded_bytes / total_bytes
                    self.emit('progress', progress)
            if d['status'] == 'finished':
                self.emit('download_complete', d['filename'])


        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(self.output_dir, '%(title)s.%(ext)s'),
            'progress_hooks': [progress_hook],
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info_dict = await loop.run_in_executor(None, lambda: ydl.extract_info(url, download=True))
                
                # The filepath of the final file is in the info_dict
                if 'filepath' in info_dict:
                    original_filepath = info_dict['filepath']
                else:
                    # Fallback for older yt-dlp versions or unexpected cases
                    original_filepath = ydl.prepare_filename(info_dict).replace('.webm', '.mp3').replace('.m4a', '.mp3')
            
            self.emit('conversion_start')
            
            # Slow down the audio
            audio = await loop.run_in_executor(None, AudioSegment.from_file, original_filepath)
            
            chunk_size = 10000 # 10 seconds
            slow_audio = AudioSegment.empty()
            
            for i in range(0, len(audio), chunk_size):
                chunk = audio[i:i+chunk_size]
                slow_chunk = chunk._spawn(chunk.raw_data, overrides={
                    "frame_rate": int(chunk.frame_rate * speed_factor)
                })
                slow_audio += slow_chunk
                self.emit('conversion_progress', (i + chunk_size) / len(audio))

            base, ext = os.path.splitext(original_filepath)
            slowed_filepath = f"{base}_slowed{ext}"
            
            await loop.run_in_executor(None, slow_audio.export, slowed_filepath, format="mp3")

            # Clean up the original file
            os.remove(original_filepath)

            self.emit('conversion_end', slowed_filepath)
            return slowed_filepath
        except yt_dlp.utils.DownloadError as e:
            self.emit('error', f"yt-dlp failed, falling back to browser download. Error: {e}")
            original_filepath = await self._download_with_browser(url)
            if original_filepath:
                # The browser download will likely be a video file, so we need to convert it to mp3
                self.emit('conversion_start')
                audio = await loop.run_in_executor(None, AudioSegment.from_file, original_filepath)
                
                chunk_size = 10000 # 10 seconds
                slow_audio = AudioSegment.empty()
            
                for i in range(0, len(audio), chunk_size):
                    chunk = audio[i:i+chunk_size]
                    slow_chunk = chunk._spawn(chunk.raw_data, overrides={
                        "frame_rate": int(chunk.frame_rate * speed_factor)
                    })
                    slow_audio += slow_chunk
                    self.emit('conversion_progress', (i + chunk_size) / len(audio))

                base, ext = os.path.splitext(original_filepath)
                slowed_filepath = f"{base}_slowed{ext}"
                
                await loop.run_in_executor(None, slow_audio.export, slowed_filepath, format="mp3")

                # Clean up the original file
                os.remove(original_filepath)

                self.emit('conversion_end', slowed_filepath)
                return slowed_filepath
            else:
                self.emit('error', "Browser download also failed.")
                return None
        except Exception as e:
            self.emit('error', e)
            return None