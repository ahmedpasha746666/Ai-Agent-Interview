# Advanced AI Interview Agent

AI interviewer that reads a resume and job description, generates a personalized
technical interview (RAG + LangGraph), runs it by text or voice with dynamic
follow-up questions, evaluates every answer, and produces a PDF/JSON report.

## Setup

```bash
pip install -r requirements.txt
```

Create `.env` with at least:

```env
OPENAI_API_KEY=your_key
LLM_MODEL=gpt-6-luna
```

All other settings have defaults in `config.py`.

## Run the backend

```bash
python run_api.py
# or
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Interactive API docs are at http://127.0.0.1:8000/docs.

Run a **single worker only**: the local Qdrant database and the LangGraph
checkpoint database can't be shared between processes.

Optional API settings in `.env`:

| Variable | Default | Purpose |
|---|---|---|
| `API_HOST` | `127.0.0.1` | Bind address |
| `API_PORT` | `8000` | Port |
| `API_CORS_ORIGINS` | localhost:3000 and localhost:5173 | Comma-separated frontend origins |
| `MAX_AUDIO_UPLOAD_MB` | `25` | Voice answer upload limit |

## Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/candidates/upload` | Upload resume and JD (multipart) |
| GET | `/api/candidates` | List candidate sessions |
| GET | `/api/candidates/{session_id}` | Profile, JD requirements, skill match |
| POST | `/api/interviews/plan` | Generate interview questions |
| GET | `/api/interviews/plans?session_id=` | List plans for a candidate |
| GET | `/api/interviews/plans/{session_id}/{interview_id}` | Get a plan |
| POST | `/api/interviews/start` | Start interview |
| POST | `/api/interviews/answer` | Submit text answer, skip or cancel |
| POST | `/api/interviews/voice-answer` | Submit audio answer (multipart) |
| GET | `/api/interviews/status?execution_id=` | Interview state and progress |
| POST | `/api/interviews/resume` | Resume an unfinished interview |
| GET | `/api/interviews` | Interview history (`?status=`, `?resumable_only=true`) |
| GET | `/api/interviews/{execution_id}/transcript` | Question and answer transcript |
| POST | `/api/evaluations/generate` | Evaluate answers of a completed interview |
| GET | `/api/evaluations` | Evaluation history |
| GET | `/api/evaluations/{evaluation_id}` | Full evaluation |
| POST | `/api/reports/generate` | Generate final report |
| GET | `/api/reports` | Report history |
| GET | `/api/reports/download?report_id=&format=pdf\|json` | Download PDF or JSON |
| GET | `/api/reports/{report_id}` | Report as JSON |
| GET | `/api/health` | Health and database statistics |

## Typical flow

```bash
# 1. Upload resume + JD (JD may also be sent as job_description_text)
curl -F "resume=@data/resumes/sample_resume.txt" \
     -F "job_description=@data/job_descriptions/sample_jd.txt" \
     http://127.0.0.1:8000/api/candidates/upload
# -> {"session_id": "...", ...}

# 2. Generate the interview plan
curl -X POST http://127.0.0.1:8000/api/interviews/plan \
     -H "Content-Type: application/json" \
     -d '{"session_id": "SESSION_ID", "difficulty": "intermediate", "total_questions": 5}'
# -> {"interview_id": "...", "questions": [...]}

# 3. Start the interview
curl -X POST http://127.0.0.1:8000/api/interviews/start \
     -H "Content-Type: application/json" \
     -d '{"session_id": "SESSION_ID", "interview_id": "INTERVIEW_ID"}'
# -> {"execution_id": "...", "current_question": {"question_id": "...", ...}}

# 4. Answer the current question until status is "completed"
curl -X POST http://127.0.0.1:8000/api/interviews/answer \
     -H "Content-Type: application/json" \
     -d '{"execution_id": "EXECUTION_ID", "question_id": "QUESTION_ID", "answer": "..."}'
#    action may be "answer", "skip" or "cancel"

#    or answer by voice (submit=false returns only the transcript for review)
curl -F "execution_id=EXECUTION_ID" -F "question_id=QUESTION_ID" \
     -F "audio=@answer.wav" http://127.0.0.1:8000/api/interviews/voice-answer

# 5. Evaluate, then build the report
curl -X POST http://127.0.0.1:8000/api/evaluations/generate \
     -H "Content-Type: application/json" -d '{"execution_id": "EXECUTION_ID"}'
curl -X POST http://127.0.0.1:8000/api/reports/generate \
     -H "Content-Type: application/json" -d '{"execution_id": "EXECUTION_ID"}'

# 6. Download the PDF
curl -o report.pdf "http://127.0.0.1:8000/api/reports/download?report_id=REPORT_ID&format=pdf"
```

## Notes

- Upload, plan, evaluation and report requests call the LLM and can take from
  several seconds to a few minutes.
- Interview state is checkpointed in `storage/checkpoints.db`, so interviews
  survive a server restart and can be resumed.
- Reports fall back to rule-based feedback if OpenAI is unavailable.
- Errors return `{"detail": "...", "error_type": "..."}`: 400 invalid input,
  404 not found, 409 request already in progress, 422 validation,
  503 service unavailable (for example a missing API key).
- Voice answers accept wav, mp3, m4a, ogg, webm and flac. Browser recordings
  (webm) are decoded automatically.
- The CLI scripts (`main_*.py`) still work alongside the API.
