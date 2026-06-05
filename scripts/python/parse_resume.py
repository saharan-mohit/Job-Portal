import os
import json
import sys
from pypdf import PdfReader
from google import genai
from dotenv import load_dotenv

load_dotenv()

def extract_text_from_pdf(pdf_path):
    try:
        reader = PdfReader(pdf_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return ""

def update_profile_from_resume(pdf_path, profile_path):
    text = extract_text_from_pdf(pdf_path)
    if not text.strip():
        print("No text extracted from PDF.")
        return

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    prompt = f"""
    You are an expert ATS resume parser. Extract the candidate's details from the following resume text.
    Return the output ONLY as a valid JSON object matching this structure exactly (leave arrays empty or strings blank if info is missing):
    {{
      "personal_info": {{
        "name": "",
        "email": "",
        "phone": "",
        "location": "",
        "linkedin": "",
        "github": ""
      }},
      "professional_summary": "",
      "experience": [
        {{
          "company": "",
          "title": "",
          "duration": "",
          "responsibilities": []
        }}
      ],
      "education": [
        {{
          "institution": "",
          "degree": "",
          "year": ""
        }}
      ],
      "skills": [],
      "projects": [
        {{
          "name": "",
          "description": "",
          "technologies": []
        }}
      ]
    }}

    Resume Text:
    {text}
    """

    try:
        print("Sending resume text to Gemini...")
        response = client.models.generate_content(
            model='gemini-2.5-flash-lite',
            contents=prompt
        )
        
        output = response.text
        if "```json" in output:
            output = output.split("```json")[1].split("```")[0].strip()
        elif "```" in output:
            output = output.split("```")[1].split("```")[0].strip()

        parsed_data = json.loads(output)
        
        # Load existing profile to retain custom_answers
        existing_profile = {}
        if os.path.exists(profile_path):
            with open(profile_path, 'r') as f:
                existing_profile = json.load(f)
                
        # Merge parsed data into existing profile
        for key in ["personal_info", "professional_summary", "experience", "education", "skills", "projects"]:
            if key in parsed_data:
                existing_profile[key] = parsed_data[key]
                
        # Ensure custom_answers exists
        if "custom_answers" not in existing_profile:
            existing_profile["custom_answers"] = {}
            
        with open(profile_path, 'w') as f:
            json.dump(existing_profile, f, indent=2)
            
        print("master_profile.json successfully updated from resume.")
        
    except Exception as e:
        print(f"Error parsing resume via Gemini: {e}")

if __name__ == "__main__":
    pdf_file = "../../data/resume.pdf"
    profile_file = "../../data/master_profile.json"
    
    # Allow override via CLI
    if len(sys.argv) > 1:
        pdf_file = sys.argv[1]
    if len(sys.argv) > 2:
        profile_file = sys.argv[2]
        
    update_profile_from_resume(pdf_file, profile_file)
