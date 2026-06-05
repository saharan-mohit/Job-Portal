import os
import json
from google import genai
from dotenv import load_dotenv

load_dotenv()

# Configure Gemini API
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def extract_requirements(job_description):
    print(f"Gemini: Extracting requirements from JD ({len(job_description)} chars)...")
    prompt = f"""
    Extract the key technical skills, soft skills, and years of experience required from the following job description.
    Output the result in a clean JSON format.

    Job Description:
    {job_description}
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-3.1-flash-lite',
            contents=prompt
        )
        print("Gemini: Requirements extraction successful.")
        return response.text
    except Exception as e:
        print(f"Gemini: Requirements extraction failed: {e}")
        raise

def match_profile_to_job(profile_data, extracted_requirements):
    print("Gemini: Matching profile to requirements...")
    prompt = f"""
    Compare the following candidate profile against the job requirements.
    
    TASKS:
    1. Identify matching skills and gaps.
    2. Select the top 5 most relevant bullet points from the candidate's experience.
    3. Write a short, professional Cover Letter (max 200 words) tailored to this specific JD.
    4. Provide a "relevance_score" between 0.0 and 1.0 based on how well the profile fits the JD.
    
    Output the result in JSON format with keys: "matching_skills", "gaps", "selected_bullet_points", "cover_letter", "relevance_score".

    Candidate Profile:
    {json.dumps(profile_data)}

    Job Requirements:
    {extracted_requirements}
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash-lite',
            contents=prompt
        )
        print("Gemini: Matching successful.")
        return response.text
    except Exception as e:
        print(f"Gemini: Matching failed: {e}")
        raise

def calculate_relevance_score_only(profile_data, extracted_requirements):
    print("Gemini: Calculating relevance score only...")
    prompt = f"""
    Compare the following candidate profile against the job requirements.
    
    TASKS:
    1. Provide a "relevance_score" between 0.0 and 1.0 based on how well the profile fits the JD.
    
    Output the result in JSON format with keys: "relevance_score".

    Candidate Profile:
    {json.dumps(profile_data)}

    Job Requirements:
    {extracted_requirements}
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash-lite',
            contents=prompt
        )
        print("Gemini: Score calculation successful.")
        return response.text
    except Exception as e:
        print(f"Gemini: Score calculation failed: {e}")
        raise

if __name__ == "__main__":
    # Example usage (will fail without API key)
    sample_jd = "We are looking for a Senior Java Developer with 5+ years of experience in Spring Boot, Kafka, and PostgreSQL."
    # requirements = extract_requirements(sample_jd)
    # print(requirements)
