from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem
from reportlab.lib.enums import TA_CENTER, TA_LEFT

def generate_pdf_resume(profile_data, output_path):
    doc = SimpleDocTemplate(output_path, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    
    # Custom Styles
    name_style = ParagraphStyle('NameStyle', parent=styles['Heading1'], alignment=TA_CENTER, fontSize=24, spaceAfter=10)
    contact_style = ParagraphStyle('ContactStyle', parent=styles['Normal'], alignment=TA_CENTER, fontSize=10, spaceAfter=20)
    section_title_style = ParagraphStyle('SectionTitle', parent=styles['Heading2'], fontSize=14, spaceBefore=15, spaceAfter=5, borderPadding=2, borderThickness=1, borderColor=colors.black, borderRadius=0)
    company_style = ParagraphStyle('CompanyStyle', parent=styles['Normal'], fontSize=12, fontWeight='bold')
    role_style = ParagraphStyle('RoleStyle', parent=styles['Normal'], fontSize=11, fontName='Helvetica-Oblique')
    bullet_style = ParagraphStyle('BulletStyle', parent=styles['Normal'], fontSize=10, leftIndent=20, spaceBefore=2)

    elements = []

    # Name
    elements.append(Paragraph(profile_data['personal_info']['full_name'], name_style))
    
    # Contact Info
    contact = f"{profile_data['personal_info']['email']} | {profile_data['personal_info']['phone']} | {profile_data['personal_info']['location']}"
    elements.append(Paragraph(contact, contact_style))

    # Experience
    elements.append(Paragraph("EXPERIENCE", section_title_style))
    for exp in profile_data['experience']:
        elements.append(Paragraph(f"<b>{exp['company']}</b> | {exp['start_date']} - {exp['end_date']}", company_style))
        elements.append(Paragraph(exp['role'], role_style))
        for bullet in exp['bullet_points']:
            elements.append(Paragraph(f"• {bullet['text']}", bullet_style))
        elements.append(Spacer(1, 10))

    # Skills
    elements.append(Paragraph("SKILLS", section_title_style))
    for skill_cat in profile_data['skills']:
        skill_text = f"<b>{skill_cat['category']}:</b> {', '.join(skill_cat['items'])}"
        elements.append(Paragraph(skill_text, bullet_style))

    doc.build(elements)
    print(f"PDF Resume generated at: {output_path}")

if __name__ == "__main__":
    import json
    with open('../../data/master_profile.json', 'r') as f:
        data = json.load(f)
    generate_pdf_resume(data, "test_resume.pdf")
