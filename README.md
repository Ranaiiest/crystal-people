# Crystal People (Lite)

Monthly performance check-ins shouldn't require a heavy HR platform—or get lost in messy spreadsheets. **Crystal People (Lite)** is a lightweight internal tool built for a 20-person team to record monthly scores, write clearer feedback, and give every employee a clean timeline of their progress.

## Problem Statement

Small teams often struggle to keep monthly reviews consistent. Managers rush through feedback with vague comments like *"good job"* or *"needs better teamwork,"* while employees have no single place to look back at how they are doing over time.

## Objective

Build a focused, two-role workspace that makes monthly check-ins fast and meaningful:
- **Managers** score team members from **1–5** on **Output Quality**, **Attendance**, and **Teamwork**, refine their written note with an optional AI coach, and submit one review per employee per month.
- **Employees** open their workspace to see their own scores and manager feedback in a clean, newest-first timeline.

## Live Demo & Screenshots

- **Live Demo:** `[Add your hosted Vercel frontend URL here]`

### Screenshots

| Manager Workspace (Review Form + AI Coach) | Employee Workspace (Monthly Timeline) |
| --- | --- |
| ![Manager Workspace](./assets/sc1.png) | ![Employee Timeline](./assets/sc2.png) |

*(Replace the two image paths above with your actual screenshots.)*

## Folder Structure

```text
crystal-people/
├── backend/
│   ├── main.py              # FastAPI entry point & CORS config
│   ├── requirements.txt     # Python dependencies
│   ├── vercel.json          # FastAPI Vercel deployment config
│   └── people/
│       ├── auth.py          # Signed demo session tokens & role guards
│       ├── coaching.py      # AI coach prompt, Groq fallback & provider routing
│       ├── config.py        # Environment loading & local/Vercel settings
│       ├── ollama.py        # Optional local Ollama auto-discovery & chat
│       ├── routes.py        # REST endpoints (/v1/...)
│       ├── schemas.py       # Strict Pydantic input/output validation
│       ├── store.py         # Supabase PostgREST client & conflict handling
│       └── users.py         # Hardcoded roster (1 manager, 20 employees)
├── supabase/
│   └── schema.sql           # reviews table, constraints, uniqueness & RLS
├── test/
│   ├── LOCAL_RUN.md         # Local setup and test commands
│   ├── test_api.py          # API, role boundary, Groq & Ollama tests
│   └── test_auth_and_schemas.py
└── web/
    ├── app/                 # Next.js layout, entry page & CSS
    ├── components/          # Workspace, ManagerForm, Timeline
    ├── lib/                 # Typed API wrapper & review helpers
    └── vercel.json          # Next.js Vercel deployment config
```

## Tech Stack & How Each Module Solves a Problem

| Tech Module | Problem It Solves |
| --- | --- |
| **Next.js + React + TypeScript (`web/`)** | Delivers a fast, responsive UI with clean role views and type-safe API calls—while keeping all database and AI keys off the browser. |
| **FastAPI + Pydantic (`backend/`)** | Acts as the secure middle layer. It validates scores (`1–5`), blocks future review months, enforces manager/employee permissions, and talks to Supabase and the LLM server-side. |
| **Supabase / PostgreSQL (`supabase/`)** | Stores one reliable row per monthly review. Database check constraints validate scores and IDs, `UNIQUE (employee_id, month)` stops duplicate reviews, and Row Level Security restricts access to the backend service key. |
| **Groq API (+ optional Local Ollama)** | Powers the AI Feedback Coach using fast free-tier models (`openai/gpt-oss-20b` with fallback to `openai/gpt-oss-120b`) and strict JSON output. Locally, it also auto-detects Ollama for offline testing; on Vercel, it routes strictly to Groq. |
| **Vercel** | Deploys the Next.js frontend and FastAPI backend cleanly as two separate projects from the same repository. |

## How the Demo Manager & Employee Setup Works

Because this is a prototype for a 20-person team, there is no password signup flow or user table:
- **Hardcoded Roster (`backend/people/users.py`):** Includes **1 manager** (*Morgan Patel*, `mgr-01`) and **20 fictional employees** (*Avery Chen* through *Emerson Yu*, `emp-01` to `emp-20`).
- **Signed Demo Sessions (`backend/people/auth.py`):** Selecting any profile calls `POST /v1/demo/login`, which returns a short-lived signed Bearer token (valid for 8 hours, signed with `itsdangerous`).
- **Strict Role Boundaries:** Only the manager token can fetch the team roster, submit reviews, or request AI coaching. When an employee loads `/v1/reviews/me`, the backend reads their identity directly from the signed token—never from a URL parameter—so each employee only sees their own history.
- **Easy Switching:** Use **Switch identity** in the top bar anytime to test both perspectives. *(Demo data only—do not enter real employee information.)*

## How AI Is Used (Feedback Coach)

Writing honest, actionable feedback is the hardest part of a monthly check-in. Rather than using AI to pick ratings or judge people, Crystal People places AI right where managers actually need help: **improving the draft comment before it gets sent.**

When a manager clicks **Get coaching suggestions**:
1. The backend sends **only the 3 scores and the draft text**—never the employee's name, ID, or past reviews.
2. The AI returns three focused items:
   - **Feedback gap:** Points out what is vague or missing from the note.
   - **Question to consider:** Prompts the manager for one real example or measurable step.
   - **Suggested rewrite:** Offers a clearer, respectful version with a next step—strictly instructed never to invent events or details.
3. The manager stays fully in control: apply the rewrite with one click, edit it manually, or ignore AI completely and submit directly.

## Quick Local Setup

1. Run `supabase/schema.sql` in your Supabase SQL Editor and fill in `.env` (`SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `GROQ_API_KEY`, `DEMO_SESSION_SECRET`).
2. Start the backend:
   ```sh
   cd backend && source .venv/bin/activate
   uvicorn main:app --reload --port 8000
   ```
3. Start the frontend:
   ```sh
   cd web && npm install && npm run dev
   ```
4. Open `http://localhost:3000`.
