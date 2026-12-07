# BriefReady

Turns a vague client message into a verified project brief for freelancers.

Team Innofusion. Backend: Samman Jaiswal. Frontend: Jatin Sharma.

**Live app:** [brief-ready-rjyv.onrender.com](https://brief-ready-rjyv.onrender.com/) &nbsp;|&nbsp; [Architecture](docs/ARCHITECTURE.md) &nbsp;|&nbsp; [Disclosures](docs/DISCLOSURES.md)

## The problem
Clients send requests like "Build a modern website quickly". A freelancer has to work out what is actually
decided, what is vague, and what was never said, and a generic chatbot will happily fill the gaps with
guesses. BriefReady shows exactly where each detail comes from.

## What it does
Paste the client's message and get:
- every detail labelled **Confirmed**, **Unclear** or **Missing**, each Confirmed and Unclear one with the client's exact quote,
- the original text highlighted side by side with the review,
- an editable brief, a checklist, and client questions in priority order, all with copy buttons.

## Why it is not just a chatbot
1. **The LLM proposes, code decides.** An item reaches the brief only if our code finds its quote in the original text. Invented quotes are dropped and counted.
2. **Missing is computed.** Gaps come from a checklist per project type, so the same message gives the same gaps every time. The LLM never lists Missing items.
3. **Vague words are caught by rule.** "ASAP", "modern", "simple" and the like are flagged by a lexicon, not by chance.
4. **The brief is built from templates** using only verified items, and any label with a number that is not in the request is rejected.
5. **No storage.** Request text is never saved or logged.

## How it works
```
Browser (React + Vite)
   |  POST /api/review
   v
FastAPI
   validate -> LLM extract -> parse -> verify quotes -> label guard -> lexicon
            -> coverage (Missing) -> brief + checklist -> questions -> response
   |
   v
Groq API (primary model, fallback model)
```
In production one service serves both the API and the built React app. Details are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Run it locally
You need Python 3.11+, Node 20+ and a free [Groq](https://console.groq.com) API key.

**Development (two terminals)**
```bash
# 1. backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # add your GROQ_API_KEY
uvicorn app.main:app --reload   # http://localhost:8000  (API docs at /docs)

# 2. frontend
cd frontend
cp .env.example .env            # VITE_API_URL=http://localhost:8000
npm install
npm run dev                     # http://localhost:5173
```

**Single server (same as production)**
```bash
cd frontend && rm -f .env && npm install && npm run build
rm -rf ../backend/static && cp -r dist ../backend/static
cd ../backend && uvicorn app.main:app    # http://localhost:8000
```

**Docker**
```bash
docker build -t briefready .
docker run --rm -p 8000:8000 --env-file backend/.env briefready
```

## Configuration (backend/.env)
| Variable | Purpose |
| --- | --- |
| `GROQ_API_KEY` | Groq key. Keep it out of git. |
| `PRIMARY_MODEL`, `FALLBACK_MODEL` | Default `openai/gpt-oss-120b` and `openai/gpt-oss-20b` |
| `FRONTEND_ORIGIN` | Only needed when the frontend is hosted separately (CORS) |
| `RATE_LIMIT` | Default `10/minute` per IP |
| `LLM_MAX_TOKENS`, `REASONING_EFFORT` | Raise the first if outputs get cut off |

## API
- `GET /health` returns `{"status":"ok"}`.
- `POST /api/review` takes `{"request_text": "..."}` (15 to 4000 characters) and returns items, brief, checklist, questions and meta.
- Errors use `{"error": {"code", "message"}}`: 400 `INPUT_TOO_SHORT`, 413 `INPUT_TOO_LONG`, 429 `RATE_LIMITED`, 502 `LLM_UNAVAILABLE`, 500 `INTERNAL`.
- Offsets in the response are UTF-16 code units, so `text.slice(start, end)` works directly in JavaScript.

## Tests and evaluation
```bash
cd backend
python -m pytest -q            # no API key needed, the LLM is mocked
python -m scripts.eval         # runs the real model on data/eval/requests.jsonl
```
The evaluation reports Confirmed precision and recall, vague-term recall, Missing-topic recall, verifier rejection rate, JSON failure rate and latency.

## Deploy
Render, Docker runtime, repo root as the root directory, `/health` as the health check. Set `GROQ_API_KEY`, `PRIMARY_MODEL`, `FALLBACK_MODEL`. The free tier sleeps when idle, so the first request can take up to a minute.

## Evaluation results
TBD. Fill in from `eval_results.json`, including the weak numbers and two failure cases.

## Project layout
```
backend/   FastAPI app (app/), data (checklists, lexicon, eval set), tests, eval script
frontend/  React + Vite app
docs/      Architecture and disclosures
Dockerfile One image: builds the React app, serves it with the API
```

## Known limitations
English first (Hinglish is only partly handled), one request at a time, the LLM can still miss items, no persistence, and the free-tier server is slow on its first request.