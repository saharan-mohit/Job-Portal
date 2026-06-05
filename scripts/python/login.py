import asyncio
import os
from playwright.async_api import async_playwright

async def main():
    print("Launching visible browser for login...")
    async with async_playwright() as p:
        user_data_dir = os.path.join(os.path.dirname(__file__), "browser_data")
        
        # Launch visibly (headless=False) so you can type your password and pass any CAPTCHAs
        browser = await p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        
        page = await browser.new_page()
        print("\nNavigating to LinkedIn...")
        await page.goto("https://www.linkedin.com/login")
        
        print("\n*** IMPORTANT ***")
        print("1. Please log into LinkedIn in the browser window that just popped up.")
        print("2. Solve any CAPTCHAs or OTPs.")
        print("3. Once you see your LinkedIn Feed, come back here and press ENTER.")
        input()
        
        print("\nSession saved! Closing browser...")
        await page.close()
        await browser.close()
        
        print("Success! Your auto_apply.py bot will now use this saved session and remain logged in.")

if __name__ == "__main__":
    asyncio.run(main())
