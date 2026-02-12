# Chinese Papers — Local Q&A Generator (Ollama)

Local, offline, browser-accessible system to fit a Chinese passage to ~200 characters and generate 10–13 IGCSE-style Traditional Chinese Q&A pairs, using Ollama.

## Phase 0 status
- Ollama installed; `qwen3:8b` present
- Python venv created at `.venv`
- Dependencies installed from `requirements.txt`

## Phase 1 status (scaffold)
- Backend: FastAPI app with `GET /health`
- Frontend: simple “Hello” page served at `/`

## Run (dev)

```powershell
cd "c:\Users\gary\chinesePapers"
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Then open `http://127.0.0.1:8000/` and `http://127.0.0.1:8000/health`.

**Note:** If port 8000 is already in use, use `--port 8001` (or another available port) to run on a different port. See `QUICK_START.md` or `SETUP.md` for details on running multiple services simultaneously.

