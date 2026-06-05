import json
import os
from jinja2 import Environment, FileSystemLoader

def generate_resume(profile_data, template_path, output_path):
    env = Environment(
        block_start_string='{%',
        block_end_string='%}',
        variable_start_string='{{',
        variable_end_string='}}',
        comment_start_string='((#',
        comment_end_string='#))',
        loader=FileSystemLoader(os.path.dirname(template_path))
    )
    
    template = env.get_template(os.path.basename(template_path))
    rendered_tex = template.render(profile_data)
    
    with open(output_path, 'w') as f:
        f.write(rendered_tex)
    
    print(f"Resume LaTeX file generated at: {output_path}")

if __name__ == "__main__":
    # Sample usage
    with open('../../data/master_profile.json', 'r') as f:
        profile = json.load(f)
    
    template_file = 'resume_template.tex'
    output_file = 'output_resume.tex'
    
    generate_resume(profile, template_file, output_file)
