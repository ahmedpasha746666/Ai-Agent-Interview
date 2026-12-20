# Advanced AI Interview Agent

**An AI interviewer that takes the first-round interview for you, so HR, managers and recruiters can spend their time only on the candidates who matter.**

Upload a resume and a job description. The AI writes a personalized technical interview, asks the questions out loud, listens to the candidate's answers, asks follow-up questions, scores every answer, and gives you a ready-made result file (score, feedback, transcript, PDF report) to help finalize the candidate.

---

## The Problem

Hiring is slow and expensive:

- HR teams, hiring managers and recruiters spend **hours every day** interviewing candidates.
- Most first-round interviews are repetitive: the same basic questions, again and again.
- Interviewers get tired, and different interviewers judge candidates differently, so results are **not consistent**.
- Good candidates wait days for a slot, and the team's time is blocked in scheduling.
- Scores and notes end up scattered in chats, notebooks and memory.

## The Solution

This project replaces the repetitive first-round interview with an AI agent.

| Without this tool | With this tool |
|---|---|
| A person interviews every candidate | The AI interviews every candidate, any time |
| Questions are the same for everyone, or made up on the spot | Questions are written from the candidate's own resume and the job description |
| Judgment is different for each interviewer | Every answer is scored in the same way |
| Notes are written by hand | Transcript, scores and feedback are saved automatically |
| Hours per candidate | Minutes of your time: just read the result |

**Result:** recruiters and managers read one clear report per candidate and quickly decide who goes to the next round.

## Who Is It For?

- **Recruiters:** screen many candidates without scheduling calls.
- **HR teams:** a fair and consistent first round for everyone.
- **Hiring managers:** see scores, feedback and full answers before spending your own time.
- **Candidates:** practice or take an interview whenever they are ready, by voice or by typing.

---

## Features

- **Personalized questions:** written from the resume and the job description, with your choice of difficulty and number of questions.
- **Hands-free voice interview:** each question is read aloud, the microphone opens, and the answer is written down automatically.
- **Text mode:** switch to typing at any time.
- **Follow-up questions:** the AI digs deeper when an answer needs it.
- **Automatic scoring and feedback** for every answer.
- **Result file:** score, feedback, full transcript, and a downloadable **PDF report**.
- **Skill match:** see how the candidate's profile fits the job requirements.
- **3D animated interviewer** (with a simple orb mode as a fallback).
- **Private accounts:** every user sees only their own interviews.
- **Runs on your own computer:** only the OpenAI calls go online. No Docker needed.

## How It Works

```
Resume + Job Description
        |
        v
  AI reads both  -->  Skill match
        |
        v
  AI writes the interview questions
        |
        v
  Live interview (voice or text, with follow-ups)
        |
        v
  AI scores every answer
        |
        v
  Results + Transcript + PDF report  -->  Decide: shortlist or reject
```

## Tech Stack

| Part | Technology |
|---|---|
| Backend | FastAPI, LangGraph, OpenAI |
| Search and storage | Local Qdrant (vector search), SQLite |
| Speech | faster-whisper (speech to text), pyttsx3 (text to speech) |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Three.js |

---

## Requirements

- Windows 10 or 11
- Python 3.14 (the version this project was tested with)
- Node.js 22.12 or newer
- An OpenAI API key

## Quick Start

### 1. Setup (only once)

```powershell
# Backend
pip install -r requirements.txt
copy .env.example .env        # then set OPENAI_API_KEY in .env

# Frontend
cd frontend
npm install
```

> The first voice answer and the first resume upload download their models (Whisper, embeddings). You need internet for this, and it takes a little longer the first time.

On a **new copy** of the project, also build the question knowledge base:

```powershell
python manage.py init-db
python manage.py kb-generate   # calls OpenAI
python manage.py kb-process
python manage.py kb-index
```

### 2. Start the app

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

### 3. Open it

Go to http://localhost:5173 and create an account. API documentation is at http://127.0.0.1:8000/docs.

To run the optimized build instead of the dev server:

```powershell
cd frontend
npm run build
npm run preview                # http://localhost:4173
```

---

## Using the App

The app has three screens: **Interviews** (your list), **New interview**, and **Results** (score, feedback and transcript).

1. **Create an account.** Accounts are stored locally, and each one sees only its own interviews.
2. **Start a new interview.** Upload a resume, paste or upload the job description (or reuse an earlier one), choose difficulty and length, then press **Start interview**. The documents are read, the questions are written, and the interview opens by itself.
3. **Answer hands-free.** Each question is read aloud, then the microphone opens.
   - Speak your answer. When you stop talking for 2 seconds (`VAD_SILENCE_SECONDS`), it is written down, shown for 4 seconds, and sent. No button is needed.
   - While it is shown you can choose **Add more**, **Edit** or **Send now**.
   - You can switch to typing at any time.
4. **See the results.** When the last question is answered, the results open and the answers are scored automatically.
   - The **Transcript** tab lists every question and answer.
   - **Download PDF report** saves the report to share with your team.

Candidate sessions created before accounts existed have no owner, so they do not appear in the app. Give them to an account with:

```powershell
python manage.py assign-sessions you@example.com
```

## 3D Interviewer

Live interviews show an animated interviewer by default. Use the small button on the portrait to switch to the orb or back. This choice is saved in the browser. If WebGL or the model is unavailable, the orb appears automatically.

- It runs locally without a camera, avatar account or API key.
- The mouth follows the volume and sound of question playback. Browser speech synthesis uses approximate movement because it does not provide audio samples.
- The microphone level triggers occasional listening nods.
- Reduced motion keeps the portrait still.

The bundled `Business_Male_01.mid.glb` comes from [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox), converted by [rocketbox-threejs](https://github.com/ch-bas/rocketbox-threejs) v0.1.4. Copyright (c) 2020 Microsoft. The [MIT license](frontend/public/interviewer/LICENSE-ROCKETBOX.md) ships with the model.

---

## Settings

Backend settings go in `.env`. `.env.example` lists all of them with their defaults. The most useful ones:

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | none | **Required** |
| `LLM_MODEL` | `gpt-6-luna` | OpenAI model |
| `LLM_REASONING_EFFORT` | `low` | Hidden reasoning per AI call. `low` replies about 2x faster; empty uses the model default |
| `WHISPER_MODEL_SIZE` | `base` | Speech recognition model. `small` is more accurate but about 4x slower on a CPU |
| `WHISPER_BEAM_SIZE` | `1` | `5` is slightly more accurate and slower |
| `VAD_SILENCE_SECONDS` | `2.0` | Pause that ends a spoken answer |
| `MAX_INTERVIEW_QUESTIONS` | `10` | Default number of questions on the setup screen |
| `EVALUATION_WORKERS` | `4` | Answers scored at the same time |
| `WARM_UP_MODELS` | `true` | Load the speech and search models when the backend starts |
| `ENABLE_TTS` | `true` | Spoken questions |
| `ALLOW_REGISTRATION` | `true` | `false` allows only the first account to sign up |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `720` | How long a sign-in lasts |
| `API_PORT` | `8000` | Backend port |

If you change `API_PORT`, copy `frontend/.env.example` to `frontend/.env` and update `VITE_API_PROXY_TARGET`. Everything in `frontend/.env` is visible in the browser, so **never put keys there**.

## Maintenance Commands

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

Stop the backend before running commands that use Qdrant, because local Qdrant allows one process at a time. `python manage.py stats --skip-vectors` is safe while the backend is running.

## Troubleshooting

| Problem | What to do |
|---|---|
| Everything is slow right after starting the backend | The models load in the background for a few seconds after start (see "Warm-up" in the backend window). |
| Transcription is slow | Close other programs; on a computer with 8 GB of RAM, memory is the limit. Keep `WHISPER_MODEL_SIZE=base`. |
| Answers are sent before you finish | Raise `VAD_SILENCE_SECONDS`, for example to `3`, and restart the backend. |
| Answers are not sent by themselves | Background noise sounds like speech. Use a headset, or press **Done**. |
| Microphone does not work | Allow it in the browser. Use `localhost` in the address, because browsers block the microphone on other non-HTTPS addresses. |
| "Storage folder ... is already accessed" | Another backend or `manage.py` command is using Qdrant. Stop it first. |
| Upload or planning returns 503 | Check `OPENAI_API_KEY` in `.env`, then restart the backend. |

---

## Project Layout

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

Every endpoint needs an `Authorization: Bearer TOKEN` header, except health, system info, auth status, register and login.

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

Errors return `{"detail": "...", "error_type": "..."}`. Another account's data returns 404.

> Run the backend with a **single worker only**. The local Qdrant and interview checkpoint databases cannot be shared between processes.