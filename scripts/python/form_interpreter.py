import json
from llm_matcher import genai

def map_profile_to_form(profile_data, form_fields):
    """
    Uses Gemini to map Master Profile data to a list of HTML form fields.
    """
    model = genai.GenerativeModel('gemini-flash-latest')
    
    prompt = f"""
    You are an expert browser automation agent. I have a JSON profile and a list of HTML input fields from a job application portal.
    
    Your task:
    For each field in the 'form_fields' list, provide the most appropriate value from the 'profile_data'.
    
    Output a JSON mapping where keys are the field 'id' or 'name' and values are the string to type.
    
    Profile Data:
    {json.dumps(profile_data)}
    
    Form Fields (extracted from DOM):
    {json.dumps(form_fields)}
    """
    
    response = model.generate_content(prompt)
    return response.text

async def extract_form_fields(page):
    """
    Extracts relevant input, textarea, and select fields from the current page.
    """
    fields = await page.evaluate('''() => {
        const inputs = Array.from(document.querySelectorAll('input, textarea, select'));
        return inputs.map(i => ({
            tag: i.tagName,
            type: i.type,
            name: i.name,
            id: i.id,
            placeholder: i.placeholder,
            label: i.labels ? i.labels[0]?.innerText : ""
        })).filter(i => i.type !== 'hidden' && i.type !== 'submit');
    }''')
    return fields
