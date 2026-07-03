# 🤖 Autonomous Research Report Generation

An AI-powered Autonomous Research Report Generation System built using **FastAPI**, **LangGraph**, and **Large Language Models (LLMs)**. The application automatically researches a given topic, generates expert analyst perspectives, conducts AI-driven interviews, synthesizes findings, and produces comprehensive research reports in **DOCX** and **PDF** formats.

---

## 🚀 Features

- 🔍 Automated Research Pipeline
- 👨‍💼 Multi-Analyst Persona Generation
- 🧠 AI-driven Interview Workflow
- 📑 Structured Research Report Generation
- 📝 Human Feedback Integration
- 🔄 LangGraph State-based Workflow
- 📄 Export Reports as DOCX and PDF
- 🌐 FastAPI Web Interface
- 🔐 User Authentication (Signup/Login)
- 🍪 Session Management using Cookies
- 📊 Health Check Endpoint
- 📂 Download Generated Reports

---

## 🏗️ Project Architecture

```
                User
                  │
                  ▼
           FastAPI Web UI
                  │
      ┌───────────┴───────────┐
      ▼                       ▼
 Authentication          Report Service
      │                       │
      ▼                       ▼
 SQLite Database      LangGraph Workflow
                              │
      ┌───────────────────────┼─────────────────────┐
      ▼                       ▼                     ▼
 Analyst Generation    Interview Graph      Report Generation
                              │
                              ▼
                    Final Research Report
                              │
               ┌──────────────┴──────────────┐
               ▼                             ▼
           DOCX Export                  PDF Export
```

---

# 🧠 Workflow

1. User logs into the application.
2. User submits a research topic.
3. AI generates domain-specific analyst personas.
4. Analysts perform research and interviews.
5. Human feedback can be provided.
6. Workflow resumes using LangGraph checkpoints.
7. AI compiles:
   - Introduction
   - Main Research Content
   - Conclusion
8. Report is exported as:
   - DOCX
   - PDF

---

# 🛠️ Tech Stack

### Backend

- FastAPI
- Python
- SQLAlchemy
- SQLite
- Passlib (bcrypt)
- LangGraph
- LangChain

### AI

- Google Gemini
- Groq LLM
- OpenAI Compatible Models

### Frontend

- HTML
- CSS
- JavaScript
- Jinja2 Templates

### Document Generation

- python-docx
- ReportLab

---

# 📂 Project Structure

```
research_and_analyst/
│
├── api/
│   ├── routes/
│   ├── services/
│   └── templates/
│
├── database/
│
├── prompts/
│
├── schemas/
│
├── workflows/
│
├── logger/
│
├── exception/
│
├── utils/
│
├── generated_report/
│
└── main.py
```

---

# 🔄 LangGraph Workflow

```
Start
   │
   ▼
Generate Analysts
   │
   ▼
Human Feedback
   │
   ▼
Interview Workflow
   │
   ▼
Generate Sections
   │
   ▼
Introduction
   │
   ▼
Content
   │
   ▼
Conclusion
   │
   ▼
Finalize Report
   │
   ▼
Save Report
   │
   ▼
End
```

---

# 🔐 Authentication

- User Registration
- Password Hashing using bcrypt
- Login Authentication
- Session Management
- Cookie-based Authentication

---

# 📄 Report Output

The generated report contains:

- Title
- Executive Summary
- Analyst Perspectives
- Introduction
- Detailed Research
- Key Insights
- References
- Conclusion

Reports are generated in:

- DOCX
- PDF

---

# 🚀 Installation

Clone the repository

```bash
git clone https://github.com/abhishekagnihotri19/automated-research-report-generation.git
```

Navigate to the project

```bash
cd automated-research-report-generation
```

Create virtual environment

```bash
uv venv
```

Activate

Windows

```bash
.venv\Scripts\activate
```

Install dependencies

```bash
uv sync
```

or

```bash
pip install -r requirements.txt
```

Run the application

```bash
uvicorn research_and_analyst.main:app --reload
```

Open

```
http://127.0.0.1:8000
```

---

# 📋 API Endpoints

| Method | Endpoint | Description |
|---------|----------|-------------|
| GET | / | Login Page |
| GET | /signup | Signup Page |
| POST | /signup | Register User |
| POST | /login | Login User |
| GET | /dashboard | Dashboard |
| POST | /generate_report | Generate Research Report |
| POST | /submit_feedback | Submit Human Feedback |
| GET | /download/{file_name} | Download Report |
| GET | /health | Health Check |

---

# 🔮 Future Improvements

- JWT Authentication
- PostgreSQL Support
- Redis Session Storage
- Email Verification
- OAuth Login
- Docker Deployment
- AWS ECS Deployment
- Report Versioning
- Vector Database Integration
- RAG-based Citation Verification
- Multi-user Support
- Background Task Queue (Celery)

---

# 🎯 Learning Objectives

This project demonstrates:

- FastAPI Backend Development
- LangGraph State Management
- Multi-Agent AI Workflows
- Prompt Engineering
- Authentication System
- SQLAlchemy ORM
- Session & Cookie Management
- AI Report Generation
- PDF & DOCX Generation
- Modular Python Architecture

---

# 👨‍💻 Author

**Abhishek Agnihotri**

AI Engineer | Data Scientist | Pharmacologist

Specializing in:

- Generative AI
- Agentic AI
- RAG Systems
- LangGraph
- FastAPI
- LLM Applications
- AI Automation

---

# ⭐ If you found this project useful

Please consider giving it a ⭐ on GitHub.