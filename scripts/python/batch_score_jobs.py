import json
import os
import requests
import time
from bs4 import BeautifulSoup
from llm_matcher import extract_requirements, calculate_relevance_score_only

def fetch_jd_text(job):
    job_company = job.get('company', 'Unknown_Company')
    jd_text = job.get('description')
    
    if not jd_text or len(jd_text) < 100:
        source_url = job.get('sourceUrl')
        if source_url and source_url != "N/A":
            print(f"  Fetching full job description from {source_url}...")
            try:
                res = requests.get(source_url, timeout=10)
                soup = BeautifulSoup(res.text, 'html.parser')
                desc = soup.find('div', class_='show-more-less-html__markup')
                if desc:
                    jd_text = desc.get_text(separator=' ', strip=True)
                else:
                    jd_text = soup.body.get_text(separator=' ', strip=True)[:3000] if soup.body else ""
            except Exception as e:
                print(f"  Error fetching JD from URL: {e}")
                
    if not jd_text or len(jd_text) < 100:
        jd_text = f"Role: {job.get('title')} at {job_company}. Location: {job.get('location', 'Unknown')}"
        
    return jd_text

def process_batch():
    jobs_file = '../../scraped_jobs.json'
    if not os.path.exists(jobs_file):
        print(f"{jobs_file} not found.")
        return

    with open(jobs_file, 'r') as f:
        jobs = json.load(f)

    with open('../../data/master_profile.json', 'r') as f:
        profile = json.load(f)

    print(f"Batch scoring {len(jobs)} jobs...")

    for idx, job in enumerate(jobs):
        start_time = time.time()
        print(f"\n[{idx+1}/{len(jobs)}] Scoring: {job.get('title')} at {job.get('company')}")
        try:
            jd_text = fetch_jd_text(job)
            
            # Combine requirement extraction and scoring into ONE prompt to save API calls
            print("  Analyzing job description and scoring candidate...")
            prompt = f"""
            You are an expert technical recruiter. Read the Job Description below and compare it against the Candidate Profile.
            
            TASK:
            1. Provide a "relevance_score" between 0.0 and 1.0 based on how well the candidate profile fits the job description.
            2. Extract the salary mentioned in the Job Description. If it is NOT mentioned, estimate the market salary range for this role at this company in its location. Format it cleanly (e.g. "₹12L - ₹18L" or "$100k - $120k").
            
            Output ONLY a valid JSON object with the keys "relevance_score" and "estimated_salary".

            Job Description:
            {jd_text}

            Candidate Profile:
            {json.dumps(profile)}
            """
            
            from google import genai
            client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
            response = client.models.generate_content(
                model='gemini-3.1-flash-lite',
                contents=prompt
            )
            
            score_raw = response.text
            if "```json" in score_raw:
                score_json = score_raw.split("```json")[1].split("```")[0].strip()
            else:
                score_json = score_raw
                
            try:
                score_data = json.loads(score_json)
                job['relevanceScore'] = score_data.get('relevance_score', 0.0)
                job['estimatedSalary'] = score_data.get('estimated_salary', 'N/A')
            except json.JSONDecodeError:
                print("  Failed to parse score JSON.")
                job['relevanceScore'] = 0.0
                job['estimatedSalary'] = 'N/A'
                
            print(f"  Score: {job['relevanceScore']}, Salary: {job['estimatedSalary']}")
            
            # Rate Limiting: Lite model free tier usually allows 15 RPM (1 request every 4 seconds). 
            # We calculate elapsed time and wait the remainder of 4.5 seconds.
            if idx < len(jobs) - 1:
                elapsed = time.time() - start_time
                remaining_wait = 4.5 - elapsed
                if remaining_wait > 0:
                    print(f"  [Rate Limit] API call took {elapsed:.1f}s. Waiting {remaining_wait:.1f}s before next job...")
                    time.sleep(remaining_wait)
                else:
                    print(f"  [Rate Limit] API call took {elapsed:.1f}s. No wait needed.")
                
        except Exception as e:
            print(f"  Error scoring job: {e}")
            job['relevanceScore'] = 0.0

    # Overwrite the file with the updated jobs containing relevanceScore
    with open(jobs_file, 'w') as f:
        json.dump(jobs, f, indent=2)
        
    print("\nBatch scoring complete.")

if __name__ == "__main__":
    process_batch()
