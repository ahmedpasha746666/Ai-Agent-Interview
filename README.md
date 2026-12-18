# Advanced AI Interview Agent

An AI interviewer that reads a resume and a job description, writes a
personalized technical interview, runs it by text or voice with follow-up
questions, scores every answer, and produces a PDF/JSON report with a learning
roadmap.

- **Backend:** FastAPI, LangGraph, OpenAI, local Qdrant, SQLite, faster-whisper,
  pyttsx3
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Three.js

Everything except the OpenAI calls runs on your own computer. Docker is not
needed.

## Requirements

- Windows 10 or 11
- Python 3.14 (the version this project was tested with)
- Node.js 22.12 or newer
- An OpenAI API key

## Setup (once)

```powershell
# Backend
pip install -r requirements.txt
copy .env.example .env        # then set OPENAI_API_KEY in .env

# Frontend
cd frontend
npm install
```

The first voice answer and the first resume upload download their models
(Whisper, embeddings), so they need an internet connection and take longer.

On a new copy of the project, also build the question knowledge base:

```powershell
python manage.py init-db
python manage.py kb-generate   # calls OpenAI
python manage.py kb-process
python manage.py kb-index
```

## Start

Use two terminals.

```powershell
# Terminal 1: backend, http://127.0.0.1:8000
python run_api.py
```

```powershell
# Terminal 2: frontend, http://localhost:5173
cd frontend
npm run dev
```

Open http://localhost:5173 and create an account. API documentation is at
http://127.0.0.1:8000/docs.

To run the optimized build instead of the dev server:

```powershell
cd frontend
npm run build
npm run preview                # http://localhost:4173
```

## Using the app

1. **Create an account.** Accounts are stored locally, and each one sees only its
   own candidates, interviews and reports.
2. **Add a candidate.** Upload a resume and upload or paste a job description.
   You get the extracted profile and a skill match.
3. **Set up the interview.** Choose difficulty, length, language, and text or
   voice. Test the microphone here.
4. **Answer the questions.** Voice answers are transcribed, and you can edit the
   text before submitting. You can skip questions, or leave and resume later.
5. **Review the results.** See the scores, feedback on each answer, the learning
   roadmap, and the PDF/JSON report.

Candidate sessions created before accounts existed have no owner, so they do not
appear in the app. Give them to an account with:

```powershell
python manage.py assign-sessions you@example.com
```

## Settings

Backend settings go in `.env`. `.env.example` lists all of them with their
defaults. The most useful ones:

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | none | Required |
| `LLM_MODEL` | `gpt-6-luna` | OpenAI model |
| `WHISPER_MODEL_SIZE` | `small` | Speech recognition model |
| `ENABLE_TTS` | `true` | Spoken questions |
| `ALLOW_REGISTRATION` | `true` | `false` allows only the first account to sign up |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `720` | How long a sign-in lasts |
| `API_PORT` | `8000` | Backend port |

If you change `API_PORT`, copy `frontend/.env.example` to `frontend/.env` and
update `VITE_API_PROXY_TARGET`. Everything in `frontend/.env` is visible in the
browser, so never put keys there.

## Maintenance commands

| Command | Purpose |
|---|---|
| `python manage.py stats` | Database and vector statistics |
| `python manage.py create-user` | Create an account |
| `python manage.py assign-sessions EMAIL` | Give ownerless sessions to an account |
| `python manage.py init-db` | Create database tables |
| `python manage.py sync-db` | Import saved JSON data into SQLite |
| `python manage.py recover-checkpoints` | Sync interview checkpoints to SQLite and JSON |
| `python manage.py reindex-candidate SESSION_ID` | Re-embed one candidate |
| `python manage.py kb-generate` | Generate the knowledge base |
| `python manage.py kb-process` | Split the knowledge base into chunks |
| `python manage.py kb-index` | Embed the knowledge base into Qdrant |

Stop the backend before running commands that use Qdrant, because local Qdrant
allows one process at a time. `python manage.py stats --skip-vectors` is safe
while the backend is running.

## Troubleshooting

| Problem | What to do |
|---|---|
| The first voice answer is slow or times out | The speech model is loading. Wait and try again. On a computer with 8 GB of RAM, close other programs or set `WHISPER_MODEL_SIZE=base`. |
| Animations are slow | Turn off the 3D orb in Settings. |
| Microphone does not work | Allow it in the browser. Use `localhost` in the address, because browsers block the microphone on other non-HTTPS addresses. |
| "Storage folder ... is already accessed" | Another backend or `manage.py` command is using Qdrant. Stop it first. |
| Upload or planning returns 503 | Check `OPENAI_API_KEY` in `.env`, then restart the backend. |

## Project layout

| Folder | Contents |
|---|---|
| `api/` | REST API, authentication, access control |
| `agents/` | Resume, planning, interview and evaluation agents |
| `services/` | Application logic |
| `rag/`, `memory/` | Chunking, embeddings, retrieval, interview state |
| `database/`, `schemas/` | SQLite repositories and data models |
| `stt/`, `tts/`, `audio/` | Speech recognition and audio |
| `reports/` | PDF and JSON reports |
| `frontend/` | Web application |
| `archive/` | Old command-line voice tools, not used by the app |
| `storage/` | All generated and private data. Not in git, so back it up yourself |

## API

Every endpoint needs an `Authorization: Bearer TOKEN` header, except health,
system info, auth status, register and login.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/system/info` | Application options |
| GET | `/api/system/voices` | Installed voices |
| GET | `/api/auth/status` | Whether sign-up is available |
| POST | `/api/auth/register` | Create an account |
| POST | `/api/auth/login` | Sign in |
| GET | `/api/auth/me` | Current account |
| POST | `/api/auth/refresh` | New access token |
| POST | `/api/auth/change-password` | Change password |
| GET | `/api/dashboard` | Dashboard statistics |
| POST | `/api/candidates/upload` | Upload resume and job description |
| GET | `/api/candidates` | List candidates |
| GET | `/api/candidates/{session_id}` | Profile, requirements and skill match |
| POST | `/api/interviews/plan` | Generate questions |
| GET | `/api/interviews/plans` | List a candidate's plans |
| GET | `/api/interviews/plans/{session_id}/{interview_id}` | Get a plan |
| POST | `/api/interviews/start` | Start an interview |
| POST | `/api/interviews/answer` | Submit a text answer, skip or cancel |
| POST | `/api/interviews/voice-answer` | Transcribe an answer and optionally submit it |
| GET | `/api/interviews/question-audio` | Question as speech (WAV) |
| GET | `/api/interviews/status` | State and progress |
| POST | `/api/interviews/resume` | Resume an interview |
| GET | `/api/interviews` | Interview history |
| GET | `/api/interviews/{execution_id}/transcript` | Transcript |
| POST | `/api/evaluations/generate` | Evaluate a completed interview |
| GET | `/api/evaluations` | List evaluations |
| GET | `/api/evaluations/{evaluation_id}` | Get an evaluation |
| POST | `/api/reports/generate` | Generate the report |
| GET | `/api/reports` | List reports |
| GET | `/api/reports/{report_id}` | Get a report |
| GET | `/api/reports/download` | Download as PDF or JSON |

Errors return `{"detail": "...", "error_type": "..."}`. Another account's data
returns 404.

Run the backend with a single worker only. The local Qdrant and interview
checkpoint databases cannot be shared between processes.
