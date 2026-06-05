# JobPortal

An automated platform to source jobs, match them to a profile, and dynamically generate optimized resumes and cover letters.

## Architecture

- **Backend:** Spring Boot (Reactive)
- **AI/LLM:** Gemini API / OpenAI API
- **Document Generation:** Python (Jinja2 + LaTeX)
- **Database:** PostgreSQL

## Project Roadmap

### Phase 1: The Master Profile
- Define the JSON structure/database schema for the "Master Resume".
- Break down experience into granular, taggable bullet points.

### Phase 2: Job Fetching
- Integrate third-party Job APIs (TheirStack, Coresignal, etc.).

### Phase 3: AI Matching & Parsing
- LLM prompting for requirement extraction, gap analysis, and drafting.

### Phase 4: Document Compilation
- Python scripts for LaTeX templating and PDF generation.

### Phase 5: Automation
- Scheduled tasks for daily pipeline execution.
