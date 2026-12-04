# C-Arena — Collaborative C Programming Practice & Assessment Platform

C-Arena is a full-stack C programming practice, contribution, moderation, and timed assessment platform inspired by LeetCode. Registered users contribute C programming questions with 6 test cases (5 hidden scored cases + 1 visible 0-mark sample case), validate their solutions with real GCC compilation inside an isolated execution sandbox, and take randomized 5-question (25-mark) timed tests.

---

## Tech Stack

- **Frontend:** React 18, Vite, Tailwind CSS, Monaco Editor (`@monaco-editor/react`), React Router, Axios, Lucide Icons
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, PyJWT, bcrypt
- **Database:** SQLite (WAL mode + enforced foreign keys & check constraints)
- **Judge / Code Execution Engine:** GCC (`-O2 -std=c11 -static -static-libgcc`) with fail-closed OS isolation:
  - **Docker mode (Linux/Docker hosts):** Ephemeral container per compile/run (`--network=none --memory=128m --cpus=0.5 --pids-limit=32 --read-only --cap-drop=ALL --security-opt=no-new-privileges --user=judge`)
  - **Windows Sandbox mode (Local Windows without Docker):** Windows Restricted Token (`DISABLE_MAX_PRIVILEGE | SANDBOX_INERT`, Administrators SID disabled, Low Integrity `S-1-16-4096`) + Kernel Mandatory Integrity Labels (`Medium + NW,NR` on database, `.env`, and sensitive files) + Windows Job Object (`ActiveProcessLimit=1`, 128 MB memory limit, CPU time limit, `KILL_ON_JOB_CLOSE`, safe UI limits) + pipe-only detached execution.

---

## Project Structure

```text
c-arena/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── README.md
├── docker/
│   ├── backend.Dockerfile
│   ├── frontend.Dockerfile
│   └── judge.Dockerfile
├── backend/
│   ├── app/
│   │   ├── api/ (admin.py, auth.py, deps.py, leaderboard.py, questions.py, submissions.py, tests.py)
│   │   ├── core/ (config.py, security.py)
│   │   ├── database/ (seed.py, session.py)
│   │   ├── judge/ (engine.py, windows_sandbox.py)
│   │   ├── models/models.py
│   │   ├── schemas/ (admin.py, auth.py, leaderboard.py, question.py, submission.py, test_session.py)
│   │   └── services/question_service.py
│   ├── tests/
│   │   ├── test_judge_pipeline.py
│   │   └── test_workflow.py
│   ├── init_db.py
│   ├── main.py
│   └── requirements.txt
└── frontend/
    ├── index.html
    ├── package.json
    ├── package-lock.json
    ├── postcss.config.js
    ├── tailwind.config.js
    ├── vite.config.js
    └── src/
        ├── components/ (CodeEditorPane.jsx, Logo.jsx, OutputConsole.jsx, ProtectedRoute.jsx)
        ├── context/AuthContext.jsx
        ├── layouts/AppLayout.jsx
        ├── pages/
        │   ├── AdminModerationPage.jsx
        │   ├── DashboardPage.jsx
        │   ├── LeaderboardPage.jsx
        │   ├── LoginPage.jsx
        │   ├── MyContributionsPage.jsx
        │   ├── PracticeQuestionPage.jsx
        │   ├── ProfilePage.jsx
        │   ├── QuestionPoolPage.jsx
        │   ├── RegisterPage.jsx
        │   ├── TestArenaPage.jsx
        │   ├── TestHistoryPage.jsx
        │   └── TestResultsPage.jsx
        ├── services/api.js
        ├── App.jsx
        ├── index.css
        └── main.jsx
```

---

## Local Development Setup

### Prerequisites
- Python 3.12+
- Node.js 20+
- 64-bit GCC compiler (`x86_64-w64-mingw32`, e.g., WinLibs POSIX UCRT on Windows, or Docker with `c-arena-judge:latest`)

### 1. Environment Configuration
Copy the example environment file and set your own `C_ARENA_SECRET_KEY`:
```powershell
Copy-Item .env.example backend\.env
```

### 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe init_db.py
.\.venv\Scripts\uvicorn.exe main:app --host 127.0.0.1 --port 8000 --reload
```

### 3. Frontend Setup
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173` in your browser. Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

### 4. Docker Setup (Optional)
Copy `.env.example` to `.env` at the repository root and set `C_ARENA_SECRET_KEY`, then run:
```bash
docker compose build
docker compose up -d
```

---

## Running Automated Tests

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v tests/test_judge_pipeline.py tests/test_workflow.py
```
