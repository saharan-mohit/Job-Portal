import asyncio
import os
import random
from playwright.async_api import async_playwright

async def human_delay(min_sec=2, max_sec=5):
    await asyncio.sleep(random.uniform(min_sec, max_sec))

async def login_and_save_session(platform="linkedin"):
    """
    Helper to let the user login manually and save the session.
    """
    async with async_playwright() as p:
        user_data_dir = f"./browser_sessions/{platform}"
        os.makedirs(user_data_dir, exist_ok=True)
        
        # Launch browser in HEADED mode so you can see it and log in
        context = await p.chromium.launch_persistent_context(
            user_data_dir,
            headless=False,
            args=["--start-maximized"]
        )
        page = context.pages[0]
        
        if platform == "linkedin":
            await page.goto("https://www.linkedin.com/login")
        elif platform == "naukri":
            await page.goto("https://www.naukri.com/nlogin/login")
            
        print(f"Please log in to {platform} in the browser window...")
        print("Once you are logged in and see your home page, come back here and press Enter.")
        input("Press Enter once logged in...")
        
        await context.close()
        print(f"Session saved for {platform}!")

async def apply_to_linkedin_job(job_url, resume_path, cover_letter_text):
    async with async_playwright() as p:
        user_data_dir = "./browser_sessions/linkedin"
        if not os.path.exists(user_data_dir):
            print("Session not found. Please run login_and_save_session('linkedin') first.")
            return

        # Launch in headless mode for auto-apply
        context = await p.chromium.launch_persistent_context(
            user_data_dir,
            headless=True
        )
        page = await context.new_page()
        
        print(f"Navigating to job: {job_url}")
        await page.goto(job_url)
        await human_delay(3, 5)

        # Look for Easy Apply button
        try:
            easy_apply_btn = await page.wait_for_selector("button.jobs-apply-button", timeout=5000)
            if easy_apply_btn:
                print("Found 'Easy Apply' button. Starting application...")
                await easy_apply_btn.click()
                await human_delay(2, 4)
                
                # This is where the complex part starts: Navigating the Easy Apply Modal
                # Note: LinkedIn's modal varies. This is a basic skeleton.
                # We would iterate through "Next" buttons, upload resume, etc.
                # For safety, I'll stop here and just print the progress.
                print("Application started in modal. Further automation logic goes here.")
                
        except Exception as e:
            print(f"Could not find Easy Apply button or error occurred: {e}")

        await context.close()

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "login":
        platform = sys.argv[2] if len(sys.argv) > 2 else "linkedin"
        asyncio.run(login_and_save_session(platform))
    else:
        print("Usage: python job_applier.py login [linkedin|naukri]")
