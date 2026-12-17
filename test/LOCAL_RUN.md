# Local Setup, Run & Testing Commands

## 1. Prerequisites
- Python **3.12+** (tested locally with **3.14**; Vercel uses **3.12** via `backend/.python-version`)
- Node.js **22** and **npm**
- Optional: local **Ollama** running at `http://localhost:11434` (e.g., `ollama pull qwen2.5:7b`)
- A valid `DEMO_SESSION_SECRET` in the root `.env` (`openssl rand -hex 32`)

## 2. Python Virtual Environment Setup (from project root)
```sh
python3 -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
```

## 3. Install Frontend Dependencies
```sh
cd web
npm install
cd ..
```

## 4. Run Both Servers Locally
Open two terminals from the project root:

**Terminal 1 — FastAPI backend (`http://localhost:8000`):**
```sh
source backend/.venv/bin/activate
cd backend
uvicorn main:app --reload --port 8000
```

**Terminal 2 — Next.js frontend (`http://localhost:3000`):**
```sh
cd web
npm run dev
```

## 5. Run the Test Suite & Build Checks
**Backend unit tests (from project root):**
```sh
source backend/.venv/bin/activate
python -m unittest discover -s test -v
```

**Frontend build & typecheck:**
```sh
cd web
npm run build && npm run check
```

## 6. Quick Local Smoke Checks
```sh
curl http://localhost:8000/health
curl http://localhost:8000/v1/providers
```
