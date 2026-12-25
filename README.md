# GAPWISE AI 🚀

🌐 **Live Website:** [Open GAPWISE AI](https://gapwise-ai-2.onrender.com)
# GAPWISE AI — Prototype 1.0

A beginner-friendly multi-agent AI tutoring MVP. It includes six separate agent modules, a central Python orchestrator, a persistent SQLite learner profile/event log, and a web dashboard.

## What works now
- Dashboard and editable learner profile
- Exam Arena with five demo questions, scoring and explanations
- Gap Detective using recorded test evidence
- Concept Master with starter lessons and a teach-back interaction
- Revision Coach with a 1/3/7/14-day schedule
- Doubt Solver with a structured problem-solving scaffold
- Study Strategist with a time-based starter plan
- Shared learner memory stored in SQLite

## Important prototype limitations
- The included questions are demo questions, **not verified JEE/NEET previous-year questions**.
- Agent responses are rule-based starter logic. They are not yet powered by Gemini.
- Mastery records currently track topic-level test accuracy, not full conceptual mastery.
- This is a local prototype, not production-ready. Before public deployment add authentication, per-user data isolation, database migrations, rate limiting, stronger validation, privacy controls and tests.

## Run on Windows
1. Install Python 3.10 or newer.
2. Open a terminal in the `backend` folder.
3. Create and activate a virtual environment:
   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   ```
4. Install packages:
   ```powershell
   pip install -r requirements.txt
   ```
5. Start the server:
   ```powershell
   uvicorn main:app --reload
   ```
6. Open `http://127.0.0.1:8000` in your browser. API docs: `http://127.0.0.1:8000/docs`.

## Run on macOS/Linux
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Then open `http://127.0.0.1:8000`.

## Project structure
```text
GAPWISE_AI/
├── backend/
│   ├── agents/
│   │   ├── base.py
│   │   ├── exam_agent.py
│   │   ├── gap_agent.py
│   │   ├── concept_agent.py
│   │   ├── revision_agent.py
│   │   ├── doubt_agent.py
│   │   └── strategy_agent.py
│   ├── data/                 # SQLite DB is created here
│   ├── database.py
│   ├── orchestrator.py
│   ├── main.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
└── README.md
```

## How the agents share memory
The API loads the learner profile before agent execution. Agent executions are written to `learning_events`. Exam submissions update topic-level counters in `mastery`. This is a small shared-memory foundation; later versions should use authenticated student IDs and PostgreSQL/Supabase.

## Suggested upgrade order
1. Add authentication and separate learner records.
2. Connect Gemini securely from the backend (never put API keys in frontend code).
3. Add verified question-bank records and exam-specific marking schemes.
4. Improve Gap Detective with prerequisite concept relationships and diagnostic questions.
5. Add evidence-based mastery assessment to Concept Master.
6. Persist revision tasks and completion status.
7. Add image-based doubt input and trusted retrieval.
8. Move SQLite to PostgreSQL/Supabase and add automated tests.
# GAPWISE-AI
Intelligent Multi-Agent AI Tutor
f1804ce40c85b25ac2efb19791ec7e522013aeb9
