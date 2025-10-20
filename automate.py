import asyncio
# patchright here!
from patchright.async_api import async_playwright

import shutil
import os
import subprocess
import time
import traceback

# To verify your profile and executable path, you can navigate to chrome://version/ in your Chrome browser. This page displays the profile path and executable path, which can help ensure you are using the correct directories in your script.

# Path to the original profile you want to copy (adjust if needed)
original_profile_dir = r"C:\Users\PC\AppData\Local\Google\Chrome\User Data\Profile 1"
# Path where we will place the copied profile for Playwright to use
copied_profile_main_dir =  r"C:\Users\PC\AppData\Local\Google\Chrome\Playwright-Data"
copied_profile_dir = r"C:\Users\PC\AppData\Local\Google\Chrome\Playwright-Data\Profile 1"
chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

async def ensure_profile_copy():
    """Stop Chrome, copy original profile to a new folder if not already copied."""
    if os.path.exists(copied_profile_dir):
        print(f"Using existing copied profile: {copied_profile_dir}")
        return

    print("Stopping Chrome processes (if any)...")
    try:
        # Force-stop any running chrome processes so the profile isn't locked while copying
        subprocess.run(["taskkill", "/IM", "chrome.exe", "/F"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
    except Exception as e:
        print("Warning: failed to stop Chrome processes:", e)

    if not os.path.exists(original_profile_dir):
        raise FileNotFoundError(f"Original profile not found: {original_profile_dir}")

    print(f"Copying profile from {original_profile_dir} to {copied_profile_dir} (may take a while)...")
    try:
        # dirs_exist_ok=True requires Python 3.8+
        shutil.copytree(original_profile_dir, copied_profile_dir, dirs_exist_ok=True)
        print("Profile copy complete.")
    except Exception as e:
        print("Failed to copy profile:")
        traceback.print_exc()
        raise

async def main():
    # Ensure we have a separate copy of the profile to avoid locking/DevTools restrictions
    try:
        await ensure_profile_copy()
    except Exception as e:
        print("Error preparing profile copy:", e)
        return

    # Start Playwright explicitly so it won't be stopped automatically when leaving a context
    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch_persistent_context(
        user_data_dir=copied_profile_main_dir,
        
        # Do NOT pass --profile-directory when using a custom user-data-dir
        args=[
            "--profile-directory=Profile 1",
            '--disable-features=DevToolsDebuggingRestrictions'
        ],
        headless=False,
        no_viewport=True,
        executable_path=chrome_path
    )
    page = await browser.new_page()
    try:
        await page.goto('http://playwright.dev', timeout=30000)
    except Exception as e:
        print("Navigation failed:", e)
        print("Current page URL:", page.url)


    # Pause the test here for manual input
    await page.pause(); 

    # Keep browser open until the user closes the browser window; detect closure and then cleanup
    print("Browser launched with copied profile. Close the browser window to trigger cleanup.")
    try:
        # Poll for the context being closed by the user. `browser` is a persistent BrowserContext.
        while not browser.is_closed():
            await asyncio.sleep(1)
        print("Detected browser context has been closed by the user.")
    except Exception as e:
        print("Monitor loop error:", e)
    finally:
        print("Cleaning up: closing browser/playwright and removing copied profile directory...")
        try:
            await browser.close()
        except Exception:
            pass
        try:
            await playwright.stop()
        except Exception:
            pass
        if os.path.exists(copied_profile_main_dir):
            try:
                shutil.rmtree(copied_profile_main_dir)
                print(f"Removed directory {copied_profile_main_dir}")
            except Exception as e:
                print("Failed to remove copied profile directory:", e)

asyncio.run(main())