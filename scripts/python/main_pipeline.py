import json
import os
import asyncio
import requests
import sys
from datetime import datetime, timedelta
from llm_matcher import extract_requirements, match_profile_to_job

# Configuration
STATIC_RESUME_PATH = "../../data/resume.pdf"
BACKEND_URL = "http://localhost:8080/api/jobs"

async def check_recent_application(company_name):
    try:
        print(f"Checking recent applications for {company_name} at {BACKEND_URL}...")
        response = requests.get(BACKEND_URL, timeout=10)
        print(f"Backend response status: {response.status_code}")
        if response.status_code == 200:
            all_jobs = response.json()
            now = datetime.now()
            thirty_days_ago = now - timedelta(days=30)
            for job in all_jobs:
                if job.get('company', '').lower() == company_name.lower() and job.get('status') == 'APPLIED':
                    try:
                        created_at_str = job.get('createdAt', '').split('.')[0].replace('Z', '')
                        created_at = datetime.fromisoformat(created_at_str)
                        if created_at > thirty_days_ago:
                            return True
                    except: continue
        return False
    except Exception as e:
        print(f"Error checking recent applications: {e}")
        return False

async def process_job_application(job, profile, output_dir):
    job_title = job.get('title', 'Unknown_Role').replace(' ', '_')
    job_company = job.get('company', 'Unknown_Company')
    app_id = f"{job_company.replace(' ', '_')}_{job_title}"
    
    print(f"\n--- Processing: {job['title']} at {job_company} ---")
    if await check_recent_application(job_company):
        print(f"Skipping {job_company}: Applied within the last 30 days.")
        return None, None

    jd_text = job.get('description')
    if not jd_text or len(jd_text) < 100:
        source_url = job.get('sourceUrl')
        if source_url and source_url != "N/A":
            print(f"Fetching full job description from {source_url}...")
            try:
                from bs4 import BeautifulSoup
                res = requests.get(source_url, timeout=10)
                soup = BeautifulSoup(res.text, 'html.parser')
                desc = soup.find('div', class_='show-more-less-html__markup')
                if desc:
                    jd_text = desc.get_text(separator=' ', strip=True)
                else:
                    jd_text = soup.body.get_text(separator=' ', strip=True)[:3000] if soup.body else ""
            except Exception as e:
                print(f"Error fetching JD from URL: {e}")
                
    if not jd_text or len(jd_text) < 100:
        jd_text = f"Role: {job['title']} at {job_company}. Location: {job.get('location', 'Unknown')}"

    print("Extracting requirements via Gemini...")
    requirements_json = extract_requirements(jd_text)
    if "```json" in requirements_json:
        requirements_json = requirements_json.split("```json")[1].split("```")[0].strip()

    print("Matching profile and generating cover letter...")
    match_result_raw = match_profile_to_job(profile, requirements_json)
    if "```json" in match_result_raw:
        match_result_json = match_result_raw.split("```json")[1].split("```")[0].strip()
    else:
        match_result_json = match_result_raw
    
    try:
        match_data = json.loads(match_result_json)
    except:
        match_data = {"relevance_score": 0.5, "cover_letter": "Failed to parse AI output."}

    relevance_score = match_data.get('relevance_score', 0.0)
    print(f"Relevance Score: {relevance_score}")
    if relevance_score < 0.6:
        print(f"Skipping {app_id} due to low relevance score.")
        return None, None

    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, f"Analysis_{app_id}.json"), 'w') as f:
        json.dump(match_data, f, indent=2)
    with open(os.path.join(output_dir, f"CoverLetter_{app_id}.txt"), 'w') as f:
        f.write(match_data.get('cover_letter', ''))

    print(f"Done processing {app_id}")
    return STATIC_RESUME_PATH, match_data.get('cover_letter', '')

async def main():
    args = sys.argv
    with open('../../data/master_profile.json', 'r') as f:
        profile = json.load(f)
    output_base = "applications"

    if "--title" in args:
        idx = args.index("--title")
        job = {
            "title": args[idx+1],
            "company": args[args.index("--company")+1] if "--company" in args else "Unknown",
            "sourceUrl": args[args.index("--url")+1] if "--url" in args else "N/A",
            "location": "India"
        }
        await process_job_application(job, profile, output_base)
    else:
        with open('../../scraped_jobs.json', 'r') as f:
            jobs = json.load(f)
        for job in jobs[:5]:
            await process_job_application(job, profile, output_base)

if __name__ == "__main__":
    asyncio.run(main())
