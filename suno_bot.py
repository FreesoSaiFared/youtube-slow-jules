import asyncio
import nodriver as uc
from nodriver import cdp
import sys
import os
import json
from suno_selectors import SunoSelectors

COOKIES_FILE = "cookies/suno_cookies.txt"

async def load_cookies(page):
    if not os.path.exists(COOKIES_FILE):
        print(f"Warning: {COOKIES_FILE} not found. Proceeding without cookies.")
        return

    try:
        with open(COOKIES_FILE, 'r') as f:
            content = f.read().strip()

        cookies = []
        if content.startswith('[') or content.startswith('{'):
            # JSON format
            cookies = json.loads(content)
        else:
            # Netscape format
            for line in content.splitlines():
                if line.startswith('#') or not line.strip():
                    continue
                parts = line.split('\t')
                if len(parts) >= 7:
                    cookie = {
                        "domain": parts[0],
                        "flag": parts[1],
                        "path": parts[2],
                        "secure": parts[3].upper() == "TRUE",
                        "expirationDate": int(parts[4]),
                        "name": parts[5],
                        "value": parts[6]
                    }
                    cookies.append(cookie)

        print(f"Injecting {len(cookies)} cookies for Suno...")

        for cookie in cookies:
             # Map fields to CDP
             cookie_params = {
                "name": cookie.get("name"),
                "value": cookie.get("value"),
                "domain": cookie.get("domain", ".suno.com"),
                "path": cookie.get("path", "/"),
                "secure": cookie.get("secure", True),
                "http_only": cookie.get("httpOnly", False),
             }
             if "expirationDate" in cookie:
                 cookie_params["expires"] = cookie["expirationDate"]

             cookie_params = {k: v for k, v in cookie_params.items() if v is not None}

             try:
                await page.send(cdp.network.set_cookie(**cookie_params))
             except Exception:
                pass

    except Exception as e:
        print(f"Error parsing/injecting cookies: {e}")

async def main():
    print("Starting Suno Bot...")

    # Start browser
    browser = await uc.start(headless=True)

    try:
        page = browser.main_tab
        await page.send(cdp.network.enable())
        await load_cookies(page)

        print(f"Navigating to {SunoSelectors.CREATE_URL}...")
        await page.get(SunoSelectors.CREATE_URL)

        # Screenshot 1: After Navigation
        await page.save_screenshot("debug_step_1_navigated.png")
        print("Screenshot saved: debug_step_1_navigated.png")

        # Wait for potential load
        await asyncio.sleep(5)

        # Attempt to paste description
        print("Looking for description input...")

        try:
            # Check if we are redirected to login
            login_btn = await page.select(SunoSelectors.LOGIN_BUTTON, timeout=5)
            if login_btn:
                print("Not logged in (Login button found). Please refresh suno_cookies.txt.")
                await page.save_screenshot("debug_step_login_required.png")
                return

            # Try to find the description input using the robust selector
            textarea = await page.select(SunoSelectors.DESCRIPTION_INPUT, timeout=10)

            if textarea:
                print("Found textarea. Pasting description...")
                description = "A lo-fi hip hop track about coding in the cloud."
                await textarea.send_keys(description)

                # Screenshot 2: After Input
                await page.save_screenshot("debug_step_2_input.png")
                print("Screenshot saved: debug_step_2_input.png")
            else:
                print("No textarea found. We might be on login page or loading failed.")
                await page.save_screenshot("debug_step_error.png")

        except Exception as e:
            print(f"Interaction failed: {e}")
            # Check for login button again in case of exception during select
            try:
                if "node with given id" in str(e) or "timeout" in str(e).lower():
                     print("Element not found. Checking for login status...")
                     # If we timed out finding textarea, maybe we are on login page but selector failed?
                     # Let's just take a screenshot
            except:
                pass

            try:
                await page.save_screenshot("debug_step_exception.png")
            except:
                pass

    except Exception as e:
        print(f"Bot failed: {e}")
    finally:
        browser.stop()

if __name__ == "__main__":
    uc.loop().run_until_complete(main())
