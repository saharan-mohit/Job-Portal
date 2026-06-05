# JobPortal: Automated Job Sourcing & Application Pipeline

JobPortal is a fully autonomous, full-stack platform designed to source jobs, match them against your resume using AI, and automatically apply to them on your behalf. It uses a combination of modern web frameworks, Python web-automation, and the Gemini API to handle complex, multi-step job applications.

## 🚀 Key Features

* **Automated Job Sourcing**: Scrapes job boards (like LinkedIn) based on your custom keywords to find recent, relevant job postings.
* **AI-Powered Resume Scoring**: Uses the Gemini LLM to analyze the job description against your `master_profile.json` and assigns a Relevance Score (0-100%).
* **Autonomous Auto-Apply Bot**: Uses Playwright and Gemini to automatically navigate job portals (Workday, SuccessFactors, Lever, etc.), map your profile data to form fields, and submit applications.
* **Profile Learning Engine**: If a company asks a custom question (e.g., "What is your notice period?"), the bot flags it. You can answer it once in the Dashboard, and the bot saves it to your profile for all future applications!
* **Verification Queue**: Jobs that get stuck on Captchas, OTPs, or complex logins are flagged in an "Action Required" queue so you can resolve them manually.
* **Sleek React Dashboard**: A dark-themed, reactive UI to track sourced jobs, view scores, upload your resume, answer pending questions, and trigger auto-applies.

---

## 🏗️ Architecture

The system is built as a highly decoupled micro-architecture:

1. **Frontend (Dashboard)**: Built with React, Vite, and TypeScript.
2. **Backend API**: Built with Spring Boot (WebFlux / Reactor) and Spring Data R2DBC for high-throughput, non-blocking requests.
3. **Database**: PostgreSQL for storing job states, scores, and URLs.
4. **Automation Engine**: Python 3.
   * **Playwright**: Drives the headless browser for scraping and auto-applying.
   * **Google GenAI (Gemini)**: Powers the semantic matching, salary extraction, and intelligent form-filling.

---

## ⚙️ Setup & Installation

### Prerequisites
* **Java 17+** (for Spring Boot)
* **Node.js 18+** (for React Frontend)
* **Python 3.9+** (for Playwright and AI Scripts)
* **PostgreSQL** running locally on port 5432.

### 1. Database Setup
Create a PostgreSQL database named `jobportal`. The Spring Boot application uses Flyway to automatically run migrations and create the necessary tables on startup.

### 2. Python Environment & API Keys
Navigate to the Python scripts directory, set up your virtual environment, and install dependencies:
```bash
cd scripts/python
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

Create a `.env` file inside `scripts/python/` and add your Gemini API Key:
```env
GEMINI_API_KEY=your_google_gemini_api_key_here
```

### 3. Your Master Profile
Your entire professional identity is stored in `data/master_profile.json`. 
Ensure this file is populated with your personal info, education, experience, and projects. The Auto-Apply bot will use this file to answer questions.

---

## 🏃‍♂️ Running the Application

You need to start both the Spring Boot Backend and the React Frontend.

**1. Start the Backend:**
Open a terminal in the `backend` folder and run:
```bash
./mvnw spring-boot:run
```
*(The backend will start on http://localhost:8080)*

**2. Start the Frontend:**
Open a new terminal in the `dashboard` folder and run:
```bash
npm install
npm run dev
```
*(The dashboard will start on http://localhost:5173)*

---

## 🎮 Usage Guide

1. **Scrape New Jobs**: Open the Dashboard and click **"Scrape New Jobs"**. The backend will spin up the Python scraper, fetch new jobs, and save them to the database.
2. **AI Scoring**: The system will automatically run `batch_score_jobs.py` in the background. Refresh the dashboard after a minute to see Relevance Scores and Estimated Salaries appear.
3. **Auto Apply**: Click the **"Auto Apply"** button next to a high-scoring job. Watch the backend terminal to see the AI bot click, type, and navigate through the application.
4. **Answer Pending Questions**: Check the **"Profile Learning"** section in the right sidebar to answer any custom employer questions the AI couldn't figure out.
5. **Resolve Verification**: If a job gets stuck on a Captcha, it will appear in the **"Action Required"** sidebar. Click "Resolve Manually" to finish the application.
