# Crystal People (Lite) — Technical Overview

## 1. Problem Statement
Crystal Group needs a simple, reliable internal tool for a 20-person team to run monthly performance check-ins. Without a dedicated workflow, managers struggle to keep monthly scores consistent and often write vague comments, while employees lack a single, organized view of their past feedback. The goal is a lightweight prototype covering both manager and employee roles, backed by Supabase, with AI used where it adds practical value.

## 2. Implementation & Tech Stack
The application uses a clean two-tier architecture—a **Next.js** web app communicating over HTTPS with a **FastAPI** backend—so database credentials and AI API keys never reach the browser.

```text
Next.js (Web UI) ── HTTPS + Signed Bearer Token ──► FastAPI (API & Validation)
                                                       ├── Supabase Postgres (reviews)
                                                       └── Groq API / Local Ollama (AI Coach)
```

- **Frontend (`web/` — Next.js 16, React 19, TypeScript):** A single responsive workspace (`Workspace.tsx`) renders role-specific views after sign-in: `ManagerForm.tsx` for submitting reviews and calling the Feedback Coach, and `Timeline.tsx` for the employee's newest-first review history. A typed fetch wrapper (`lib/api.ts`) handles bearer auth, timeouts, and error messages.
- **Backend (`backend/` — FastAPI, Python, Pydantic v2):**
  - **Demo Auth & Role Guards (`auth.py`, `users.py`):** Stores 1 hardcoded manager (`mgr-01`) and 20 fictional employees (`emp-01` to `emp-20`). Signing in issues an `itsdangerous` signed token (8-hour expiry). FastAPI dependencies enforce role boundaries: only managers can view the roster, submit reviews, or request coaching, and employee timelines always query by the token's user ID.
  - **Strict Validation (`schemas.py`, `routes.py`):** Pydantic enforces integer scores (`1–5`), non-empty comments (`≤ 2,000` chars), valid employee IDs, and first-of-month dates that cannot be in the future (UTC).
- **Database (`supabase/schema.sql` — Supabase / PostgreSQL):** A single `public.reviews` table stores one row per monthly review (`employee_id`, `manager_id`, `month`, three score columns, `comment`, `created_at`). Check constraints mirror backend validation, `UNIQUE (employee_id, month)` prevents duplicate monthly entries (mapped to HTTP `409`), and Row Level Security limits access strictly to `service_role` via PostgREST (`store.py`).
- **AI Feedback Coach (`coaching.py`, `ollama.py`):** Uses Groq's free-tier API with strict JSON Schema output (`focus`, `follow_up_question`, `suggested_comment`) and automatic model fallback (`openai/gpt-oss-20b` → `openai/gpt-oss-120b`). Only the 3 scores and draft comment are sent—no employee identity or history. Locally, the backend can also route to Ollama; on Vercel, it locks to Groq.
- **Deployment & Testing:** Deployed as two Vercel projects (`web/` and `backend/`) with CORS restricted to `WEB_ORIGIN`. Verified offline using Python `unittest` suites (`test/`) with mocked database and LLM responses.

## 3. How to Use the Application
1. **Sign In:** Open the app and select a demo profile from the dropdown (no password required).
2. **As a Manager (*Morgan Patel*):**
   - Pick a team member and review month, select **1–5** scores for **Output Quality**, **Attendance**, and **Teamwork**, and write a brief comment.
   - *(Optional)* Click **Get coaching suggestions** in the right-hand **Feedback coach** panel to see what's missing, review a follow-up question, and optionally click **Use rewrite as draft**.
   - Click **Submit review**. Submitting a second review for the same employee and month is automatically blocked.
3. **As an Employee (e.g., *Avery Chen*):**
   - Click **Switch identity** in the top bar and choose an employee profile.
   - View all submitted monthly scores and manager feedback sorted newest-first—scoped strictly to that employee.
