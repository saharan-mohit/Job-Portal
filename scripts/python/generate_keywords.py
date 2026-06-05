import os
import json
import sys
from google import genai
from dotenv import load_dotenv

load_dotenv()

def generate_keywords(profile_path):
    if not os.path.exists(profile_path):
        print('["Software Developer", "Java Developer"]')
        return

    with open(profile_path, 'r') as f:
        profile = json.load(f)
        
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    prompt = f"""
    Based on the following candidate profile, generate the 3 most effective job search keywords or titles.
    Return the result ONLY as a JSON array of 3 strings. Example: ["Frontend Engineer", "React Developer", "UI Developer"]

    Profile:
    {json.dumps(profile)}
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash-lite',
            contents=prompt
        )
        
        output = response.text
        if "```json" in output:
            output = output.split("```json")[1].split("```")[0].strip()
        elif "```" in output:
            output = output.split("```")[1].split("```")[0].strip()

        # Verify it's a valid JSON array
        parsed = json.loads(output)
        if isinstance(parsed, list):
            print(json.dumps(parsed))
        else:
            print('["Software Engineer"]')
    except Exception as e:
        print('["Software Engineer"]') # Fallback

if __name__ == "__main__":
    profile_file = "../../data/master_profile.json"
    generate_keywords(profile_file)
