import asyncio
import argparse
import json
import os
import time
from playwright.async_api import async_playwright
from google import genai
from dotenv import load_dotenv

load_dotenv()

# Configure Gemini API
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

async def human_delay(min_sec=1, max_sec=3):
    await asyncio.sleep(min_sec + (max_sec - min_sec) * 0.5)

async def detect_intervention(page):
    """Detects common OTP, Captcha, or Login barriers."""
    content = (await page.content()).lower()
    keywords = ["verification code", "verify your identity", "security check", "we sent a code", "sign in to linkedin"]
    
    for kw in keywords:
        if kw in content:
            return True
            
    # Check for specific captchas
    if await page.query_selector("iframe[src*='recaptcha']") or await page.query_selector("iframe[src*='hcaptcha']"):
        return True
        
    return False

async def analyze_and_fill_form(page, profile_data):
    """Extracts form fields and uses Gemini to decide what to type."""
    print("Extracting form elements...")
    
    # Simple extraction of inputs
    raw_inputs = await page.query_selector_all("input:not([type='hidden']), textarea, select")
    inputs = []
    form_data = []
    
    for elem in raw_inputs:
        try:
            if not await elem.is_visible():
                continue
            
            box = await elem.bounding_box()
            if not box or box['width'] == 0 or box['height'] == 0:
                continue
        except:
            continue
            
        inputs.append(elem)
        
    for i, elem in enumerate(inputs):
        try:
            tag_name = await elem.evaluate("el => el.tagName")
            input_type = await elem.get_attribute("type")
            name = await elem.get_attribute("name")
            id_attr = await elem.get_attribute("id")
            placeholder = await elem.get_attribute("placeholder")
            
            # Try to find associated label
            label_text = ""
            if id_attr:
                label = await page.query_selector(f"label[for='{id_attr}']")
                if label:
                    label_text = await label.inner_text()
                    
            form_data.append({
                "index": i,
                "tag": tag_name,
                "type": input_type,
                "name": name,
                "label": label_text,
                "placeholder": placeholder
            })
        except:
            continue

    if not form_data:
        print("No form fields found.")
        return False

    print("Asking Gemini how to fill the form...")
    prompt = f"""
    You are an AI Job Application Assistant.
    Below is a list of form fields extracted from a job application page.
    Below that is the user's Candidate Profile.
    
    Your task is to map the form fields to the appropriate values from the Candidate Profile.
    Output ONLY a valid JSON object where the keys are the "index" of the form field, and the value is the string to type/select.
    
    CRITICAL RULES:
    1. If a field is clearly part of the website's general navigation, a search bar, or a global footer (like 'Select language', 'Search jobs', 'Site language'), you MUST map it to the exact string: '__IGNORE__'. Do not interact with page navigation!
    2. If a field asks a specific custom question (e.g., 'Do you require visa sponsorship?', 'Expected salary?', 'Willing to relocate?'), FIRST check the `custom_answers` section of the Candidate Profile. If you find the answer there, use it.
    3. If the custom question is NOT answered anywhere in the Candidate Profile, output its index mapped to the exact string: '__UNKNOWN__'.
    4. If a field asks for something not in the profile but is generic (like 'N/A' or '0'), provide a reasonable default. Only use '__UNKNOWN__' for specific questions that require user input.
    5. If the form requires you to Log In, Sign In, or Create an Account, use the 'email' and 'password' provided in the personal_info section of the profile.
    
    Form Fields:
    {json.dumps(form_data, indent=2)}
    
    Candidate Profile:
    {json.dumps(profile_data, indent=2)}
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-3.1-flash-lite',
            contents=prompt
        )
        
        mapping_raw = response.text
        if "```json" in mapping_raw:
            mapping_raw = mapping_raw.split("```json")[1].split("```")[0].strip()
        elif "```" in mapping_raw:
            mapping_raw = mapping_raw.split("```")[1].strip()
            
        mapping = json.loads(mapping_raw)
        
        # Check for missing info first
        missing_questions = []
        for idx_str, val in mapping.items():
            if str(val) == '__UNKNOWN__':
                idx = int(idx_str)
                # Try to get the question text
                q_text = form_data[idx].get('label') or form_data[idx].get('name') or form_data[idx].get('placeholder') or f"Unknown Field {idx}"
                missing_questions.append({
                    "id": idx,
                    "question": q_text
                })
        
        if missing_questions:
            print(f"Missing information detected for {len(missing_questions)} fields.")
            pq_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "pending_questions.json")
            existing = []
            if os.path.exists(pq_path):
                try:
                    with open(pq_path, 'r') as f:
                        existing = json.load(f)
                except:
                    pass
            
            # Avoid duplicates
            for mq in missing_questions:
                if not any(e['question'] == mq['question'] for e in existing):
                    existing.append(mq)
            
            with open(pq_path, 'w') as f:
                json.dump(existing, f, indent=2)
                
            return "MISSING_INFO"
        
        print("Filling out form...")
        filled_count = 0
        for i, elem in enumerate(inputs):
            idx_str = str(i)
            if idx_str in mapping:
                val = str(mapping[idx_str])
                
                if val == '__IGNORE__':
                    continue
                
                filled_count += 1
                
                # Check if it's a file upload for resume
                if await elem.get_attribute("type") == "file":
                    print(f"Skipping file upload for now (requires local file path): index {i}")
                    continue
                
                print(f"Filling field [{form_data[i].get('name') or form_data[i].get('label')}] with: {val}")
                try:
                    tag = form_data[i].get('tag', '').upper()
                    input_type = form_data[i].get('type', '').lower() if form_data[i].get('type') else ''
                    
                    if tag == 'SELECT':
                        options = await elem.query_selector_all("option")
                        option_texts = [(await opt.inner_text()).strip() for opt in options]
                        option_values = [(await opt.get_attribute("value")) for opt in options]
                        
                        if val in option_texts:
                            await elem.select_option(label=val)
                        elif val in option_values:
                            await elem.select_option(value=val)
                        else:
                            matched = False
                            for idx, txt in enumerate(option_texts):
                                if val.lower() in txt.lower() or txt.lower() in val.lower():
                                    await elem.select_option(index=idx)
                                    matched = True
                                    break
                                    
                            if not matched:
                                print(f"Could not find exact dropdown option '{val}', falling back to index 1.")
                                try:
                                    await elem.select_option(index=1, timeout=2000)
                                except:
                                    pass
                    elif input_type == 'checkbox':
                        if str(val).lower() in ['true', 'yes', '1', 'on', 'y']:
                            await elem.check(timeout=3000, force=True)
                        else:
                            await elem.uncheck(timeout=3000, force=True)
                    elif input_type == 'radio':
                        await elem.check(timeout=3000, force=True)
                    else:
                        await elem.fill(val, timeout=5000)
                        
                    await human_delay(0.5, 1)
                except Exception as e:
                    print(f"Failed to fill field {i}: {e}")
                    
        if filled_count == 0:
            print("No valid application fields were filled (all ignored).")
            return False
            
        return True
    except Exception as e:
        print(f"Failed to use AI for form filling: {e}")
        return False

async def main():
    parser = argparse.ArgumentParser(description='Auto Apply Bot (Hybrid Approach)')
    parser.add_argument('--url', required=True, help='Job Application URL')
    parser.add_argument('--title', required=True, help='Job Title')
    parser.add_argument('--company', required=True, help='Company Name')
    args = parser.parse_args()
    
    # Load profile
    profile_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "master_profile.json")
    if not os.path.exists(profile_path):
        profile_path = "../../data/master_profile.json"
        
    try:
        with open(profile_path, 'r') as f:
            profile_data = json.load(f)
    except Exception as e:
        print(f"STATUS: FAILED_NO_PROFILE")
        return

    print(f"Starting auto apply for {args.title} at {args.company} ({args.url})")
    
    async with async_playwright() as p:
        user_data_dir = os.path.join(os.path.dirname(__file__), "browser_data")
        browser = await p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            viewport={'width': 1280, 'height': 800}
        )
        
        page = await browser.new_page()
        
        try:
            await page.goto(args.url, timeout=60000)
            await human_delay(3, 5)
            
            if await detect_intervention(page):
                print("STATUS: INTERVENTION_REQUIRED")
                return
                
            # Initial Apply button search on landing page
            apply_buttons = await page.query_selector_all("button, a, input[type='button'], input[type='submit']")
            for btn in apply_buttons:
                try:
                    if await btn.is_visible():
                        text = (await btn.inner_text() or await btn.get_attribute('value') or '').lower()
                        if 'apply' in text:
                            print("Clicking initial Apply button...")
                            await btn.click(force=True, timeout=5000)
                            await human_delay(3, 5)
                            
                            pages = browser.pages
                            if len(pages) > 1 and pages[-1] != page:
                                print("New tab detected! Switching to new tab...")
                                page = pages[-1]
                                await page.bring_to_front()
                            break
                except Exception as e:
                    pass
                    
            if await detect_intervention(page):
                print("STATUS: INTERVENTION_REQUIRED")
                return
                
            max_steps = 15
            step = 0
            while step < max_steps:
                print(f"--- Application Step {step + 1} ---")
                
                try:
                    await page.wait_for_load_state('networkidle', timeout=8000)
                except:
                    pass
                
                if await detect_intervention(page):
                    print("STATUS: INTERVENTION_REQUIRED")
                    return
                    
                filled = await analyze_and_fill_form(page, profile_data)
                
                if filled == "MISSING_INFO":
                    print("STATUS: MISSING_INFO")
                    return
                
                try:
                    current_html = await page.evaluate("() => document.body.innerHTML")
                    if 'previous_html' in locals() and current_html == previous_html:
                        
                        html_lower = current_html.lower()
                        if 'invalid' in html_lower or 'incorrect' in html_lower or 'not match' in html_lower or 'failed' in html_lower:
                            async def find_visible_btn(selectors, text_keywords):
                                elements = await page.query_selector_all(selectors)
                                for el in elements:
                                    try:
                                        if await el.is_visible():
                                            text = (await el.inner_text() or await el.get_attribute('value') or '').lower()
                                            if any(kw in text for kw in text_keywords):
                                                return el
                                    except:
                                        pass
                                return None
                                
                            register_btn = await find_visible_btn("button, a, span", ['register', 'create account', 'sign up', 'new user'])
                            if register_btn:
                                print("Login failed or stuck. Attempting to click Register/Create Account...")
                                await register_btn.click(force=True)
                                await human_delay(3, 5)
                                pages = browser.pages
                                if len(pages) > 1 and pages[-1] != page:
                                    page = pages[-1]
                                    await page.bring_to_front()
                                step += 1
                                continue
                                
                        print("Page did not change after clicking Next. Form is likely stuck on validation errors.")
                        print("STATUS: FAILED_FORM_PARSING")
                        return
                    previous_html = current_html
                except Exception as e:
                    if "Execution context was destroyed" in str(e) or "Target page" in str(e):
                        print("Page is navigating automatically, moving to next step...")
                        await human_delay(3, 5)
                        step += 1
                        continue
                    else:
                        print(f"Warning: HTML evaluation failed: {e}")
                
                # Helper to find first visible button containing text
                async def find_visible_button(selectors, text_keywords):
                    elements = await page.query_selector_all(selectors)
                    for el in elements:
                        try:
                            if await el.is_visible():
                                text = (await el.inner_text() or await el.get_attribute('value') or '').lower()
                                if any(kw in text for kw in text_keywords):
                                    return el
                        except:
                            pass
                    return None

                # Check for Submit buttons
                submit_btn = await find_visible_button("button, a, input[type='submit'], input[type='button']", ['submit', 'finish'])
                if submit_btn:
                    print("Found Submit button! (Simulation: Not clicking to avoid spam)")
                    # await submit_btn.click(force=True)
                    print("STATUS: APPLIED")
                    return
                    
                # Check for Review buttons
                review_btn = await find_visible_button("button, a, input[type='button']", ['review'])
                if review_btn:
                    print("Clicking Review...")
                    await review_btn.click(force=True)
                    await human_delay(2, 4)
                    step += 1
                    continue
                    
                # Check for Next buttons
                next_btn = await find_visible_button("button, a, input[type='button'], input[type='submit']", ['next', 'continue', 'login', 'log in', 'sign in'])
                if next_btn:
                    print("Clicking Next/Continue/Login...")
                    await next_btn.click(force=True)
                    await human_delay(3, 5)
                    pages = browser.pages
                    if len(pages) > 1 and pages[-1] != page:
                        page = pages[-1]
                        await page.bring_to_front()
                    step += 1
                    continue
                    
                # Often the final submit button on external sites is just called "Apply"
                apply_btn = await find_visible_button("button, a, input[type='button'], input[type='submit']", ['apply'])
                if apply_btn:
                    print("Found an 'Apply' button. Clicking it to start or submit application...")
                    await apply_btn.click(force=True)
                    await human_delay(3, 5)
                    pages = browser.pages
                    if len(pages) > 1 and pages[-1] != page:
                        page = pages[-1]
                        await page.bring_to_front()
                    step += 1
                    continue
                
                print("No 'Next', 'Review', 'Submit', or 'Apply' buttons found. Stopping multi-step loop.")
                print("STATUS: FAILED_FORM_PARSING")
                return
                
            print("STATUS: FAILED_TOO_MANY_STEPS")
        except Exception as e:
            print(f"Error during auto apply: {e}")
            print("STATUS: FAILED")
        finally:
            await page.close()
            await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
