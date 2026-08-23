# Prep Room — AI Interview Prep Bot

**🔗 Live demo:** [your-actual-url.onrender.com](https://your-actual-url.onrender.com) *(may take 30-50s to load if idle — free tier cold start)*

Project 05 in the portfolio series. A mock-interview app that generates
role-specific questions, scores your spoken/typed answers, and files a
final evaluation report — like sitting a real interview loop.

## Features
- **Question generation** — technical, behavioral, or DSA questions tailored to role + seniority (Groq API)
- **Resume-aware questions** — paste your resume; a lightweight FAISS index (TF-IDF vectors, no model download needed) pulls relevant chunks into the prompt
- **Live scoring** — every answer gets a 0-10 score plus strengths/improvements, checked against STAR structure for behavioral questions
- **Final report** — an overall score, a READY / NEEDS PREP / NOT READY verdict, and a full transcript
- **Session history** — every past mock interview saved to SQLite

## Stack
Flask · Groq API (openai/gpt-oss-120b) · SQLite · FAISS + scikit-learn (TF-IDF) · vanilla HTML/CSS/JS frontend

## Screenshots

**Setup — target role, level, and resume**
![Setup screen](screenshots/01-setup-filled.png)

**Mock interview — live transcript and scoring**
![Interview transcript](screenshots/02-interview-transcript.png)

**Evaluation report — overall score and verdict**
![Evaluation report](screenshots/03-report-stamp.png)

**Session history**
![Past sessions](screenshots/04-history.png)

## Setup

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env      # Windows: copy .env.example .env
# then open .env and fill in your real GROQ_API_KEY (and SECRET_KEY)

python app.py
```

Keys load automatically from `.env` on every run — no need to set them in
the terminal each session. `.env` is gitignored, so your key never gets
committed.

Visit `http://localhost:5000`.

## Project structure
```
app.py                    # Flask routes
interview_bot/
  db.py                   # SQLite persistence (sessions, exchanges)
  groq_client.py          # question generation, answer evaluation, final report
  resume_index.py         # FAISS + TF-IDF resume chunk retrieval
templates/                # index, interview, report, history
static/css/style.css      # design tokens + styling
static/js/                # (interview logic is inline in interview.html)
```

## Deployment notes
Same pattern as previous projects in the series — deployable to Render.com
as a Flask web service. Set `GROQ_API_KEY` and `SECRET_KEY` as environment
variables in the dashboard; SQLite file persists on disk (use a persistent
disk on Render, or swap for a managed Postgres if you need it to survive
redeploys).
