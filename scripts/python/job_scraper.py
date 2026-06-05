import asyncio
import random
import json
import requests
import sys
from playwright.async_api import async_playwright

async def human_delay(min_sec=2, max_sec=5):
    await asyncio.sleep(random.uniform(min_sec, max_sec))

async def scrape_platform(context, url, platform_name, container_selector, fields, results_list, company_counts):
    page = await context.new_page()
    try:
        print(f"Scraping {platform_name}...")
        await page.goto(url, timeout=60000)
        await human_delay(5, 8)
        
        containers = await page.query_selector_all(container_selector)
        for container in containers:
            company_elem = await container.query_selector(fields['company'])
            if not company_elem:
                continue
                
            company_name = (await company_elem.inner_text()).strip()
            
            # Filter: Max 2 jobs per company globally in this session
            current_count = company_counts.get(company_name.lower(), 0)
            if current_count >= 2:
                continue

            title_elem = await container.query_selector(fields['title'])
            link_elem = await container.query_selector(fields['link'])
            
            if title_elem:
                results_list.append({
                    "title": (await title_elem.inner_text()).strip(),
                    "company": company_name,
                    "sourceUrl": await link_elem.get_attribute("href") if link_elem else "N/A",
                    "source": platform_name,
                    "applicationType": "EXTERNAL",
                    "status": "PENDING"
                })
                company_counts[company_name.lower()] = current_count + 1
                
                # Safety break per source
                if len(results_list) > 50: 
                    break
    except Exception as e:
        print(f"{platform_name} error: {e}")
    finally:
        await page.close()

async def scrape_all_sources(keywords=None):
    if not keywords:
        keywords = ["Software Developer", "Java", "Backend Developer", "C++"]
    location = "India"
    all_jobs = []
    company_counts = {} # Track jobs per company globally in this run
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        
        for kw in keywords:
            print(f"\n--- Searching for: {kw} ---")
            
            # 1. LinkedIn (Past 24 Hours)
            linkedin_url = f"https://www.linkedin.com/jobs/search?keywords={kw.replace(' ', '%20')}&location={location.replace(' ', '%20')}&f_TPR=r86400"
            await scrape_platform(context, linkedin_url, "LinkedIn", ".base-card", {
                "title": ".base-search-card__title",
                "company": ".base-search-card__subtitle",
                "link": "a.base-card__full-link"
            }, all_jobs, company_counts)

            # 2. Naukri (Skeleton ready)
            # naukri_url = f"https://www.naukri.com/{kw.replace(' ', '-')}-jobs-in-{location}?daysHot=1"

        await browser.close()
    return all_jobs

if __name__ == "__main__":
    kw_arg = None
    if len(sys.argv) > 1:
        try:
            kw_arg = json.loads(sys.argv[1])
        except Exception:
            kw_arg = [k.strip() for k in sys.argv[1].split(",")]

    # Run the multi-source scraper
    scraped_jobs = asyncio.run(scrape_all_sources(keywords=kw_arg))
    
    if scraped_jobs:
        # Deduplicate by company + title
        seen = set()
        unique_jobs = []
        for j in scraped_jobs:
            identifier = f"{j['company']}_{j['title']}".lower()
            if identifier not in seen:
                seen.add(identifier)
                unique_jobs.append(j)
        
        print(f"Scraped {len(unique_jobs)} unique jobs from past 24 hours.")
        with open("scraped_jobs.json", "w") as f:
            json.dump(unique_jobs[:20], f, indent=2)
    else:
        print("No jobs found.")
