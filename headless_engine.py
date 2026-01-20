import asyncio
import nodriver as uc
from nodriver import cdp
import json
import os
import sys
import traceback
from pydub import AudioSegment
import yt_dlp
import functools

# Configuration
COOKIES_FILE = "cookies/youtube_cookies.json"
NETSCAPE_COOKIES_FILE = "cookies/youtube_cookies_netscape.txt"

def json_to_netscape(json_path, netscape_path):
    try:
        with open(json_path, 'r') as f:
            cookies = json.load(f)

        with open(netscape_path, 'w') as f:
            f.write("# Netscape HTTP Cookie File\n")
            f.write("# This file is generated from JSON cookies.\n\n")

            for cookie in cookies:
                domain = cookie.get('domain', '')
                # initial dot means include subdomains -> TRUE
                flag = "TRUE" if domain.startswith('.') else "FALSE"
                path = cookie.get('path', '/')
                secure = "TRUE" if cookie.get('secure', False) else "FALSE"

                # Expiry
                expiry = cookie.get('expirationDate', cookie.get('expiry'))
                if expiry is None:
                    # Session cookie, use something far in future or 0
                    expiry = 0
                else:
                    expiry = int(expiry)

                name = cookie.get('name', '')
                value = cookie.get('value', '')

                f.write(f"{domain}\t{flag}\t{path}\t{secure}\t{expiry}\t{name}\t{value}\n")
        return True
    except Exception as e:
        print(f"Error converting cookies: {e}")
        return False

async def inject_cookies(page):
    if not os.path.exists(COOKIES_FILE):
        print(f"Warning: {COOKIES_FILE} not found. Proceeding without cookies.")
        return

    try:
        with open(COOKIES_FILE, 'r') as f:
            cookies = json.load(f)

        print(f"Injecting {len(cookies)} cookies...")

        for cookie in cookies:
            cookie_params = {
                "name": cookie.get("name"),
                "value": cookie.get("value"),
                "domain": cookie.get("domain", ".youtube.com"),
                "path": cookie.get("path", "/"),
                "secure": cookie.get("secure", True),
                "http_only": cookie.get("httpOnly", True),
                "same_site": cookie.get("sameSite", "Lax"),
            }

            if "expirationDate" in cookie:
                cookie_params["expires"] = cookie["expirationDate"]
            elif "expiry" in cookie:
                 cookie_params["expires"] = cookie["expiry"]

            cookie_params = {k: v for k, v in cookie_params.items() if v is not None}

            try:
                await page.send(cdp.network.set_cookie(**cookie_params))
            except Exception:
                pass

    except Exception as e:
        print(f"Error reading/injecting cookies: {e}")

async def main(video_url):
    print(f"Starting headless engine for {video_url}")

    # Launch browser
    browser = await uc.start(headless=True)

    try:
        page = browser.main_tab
        await page.send(cdp.network.enable())

        await inject_cookies(page)

        print(f"Navigating to {video_url}")
        await page.get(video_url)

        try:
            await page.wait_for("ytd-app", timeout=20)
        except Exception:
            print("Timeout waiting for ytd-app. Page might not have loaded correctly.")

        print("Verifying login status...")
        try:
             avatar = await page.select("button#avatar-btn", timeout=10)
             if not avatar:
                 avatar = await page.select("ytd-topbar-menu-button-renderer #img", timeout=5)

             if not avatar:
                 print("Authentication Failed: Please refresh cookies.json")
                 sys.exit(1)
             else:
                 print("Login verified (Avatar found).")

        except Exception as e:
             print(f"Login check failed: {e}")
             print("Authentication Failed: Please refresh cookies.json")
             sys.exit(1)

        # Download Audio (blocking, run in executor)
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, download_audio, video_url)

    except SystemExit:
        raise
    except Exception as e:
        print(f"An error occurred: {e}")
        traceback.print_exc()
        sys.exit(1)

    finally:
        browser.stop()
        # Clean up netscape cookies if created
        if os.path.exists(NETSCAPE_COOKIES_FILE):
            try:
                os.remove(NETSCAPE_COOKIES_FILE)
            except:
                pass

def download_audio(url):
    print("Downloading audio with yt-dlp...")

    # Convert cookies for yt-dlp
    if os.path.exists(COOKIES_FILE):
        json_to_netscape(COOKIES_FILE, NETSCAPE_COOKIES_FILE)
        cookie_file = NETSCAPE_COOKIES_FILE
    else:
        cookie_file = None

    if os.path.exists("downloaded_audio.mp3"):
        try:
            os.remove("downloaded_audio.mp3")
        except OSError:
            pass

    ydl_opts = {
        'format': 'bestaudio/best',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'outtmpl': 'downloaded_audio',
        'quiet': True,
        'no_warnings': True
    }

    if cookie_file:
        ydl_opts['cookiefile'] = cookie_file

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        if not os.path.exists("downloaded_audio.mp3"):
             # Sometimes extension is part of filename logic, but we forced mp3
             pass

        print("Download complete.")
        process_audio("downloaded_audio.mp3")

    except Exception as e:
        print(f"Download failed: {e}")
        sys.exit(1)

def process_audio(filepath):
    print("Processing audio (slowing tempo to 20%)...")
    if not os.path.exists(filepath):
        print(f"Error: {filepath} not found.")
        return

    try:
        audio = AudioSegment.from_mp3(filepath)
        new_sample_rate = int(audio.frame_rate * 0.2)
        if new_sample_rate < 1000:
             new_sample_rate = 1000

        slow_audio = audio._spawn(audio.raw_data, overrides={'frame_rate': new_sample_rate})
        slow_audio = slow_audio.set_frame_rate(audio.frame_rate)

        output_file = "processed_audio.mp3"
        slow_audio.export(output_file, format="mp3")
        print(f"Processed audio saved to {output_file}")

    except Exception as e:
        print(f"Audio processing failed: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python headless_engine.py <video_url>")
        sys.exit(1)

    url = sys.argv[1]
    uc.loop().run_until_complete(main(url))
