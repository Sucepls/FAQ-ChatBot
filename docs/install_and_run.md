# Installation and Execution Guide

This guide provides a complete, low-friction setup for both:
- Docker Compose runtime (recommended for reviewers)
- Local Python runtime (without Docker)

The goal is reproducible startup with minimal troubleshooting.
This project is intended to be run locally by reviewers.
Use the Docker Quick Path as the default evaluation route.
Local Python runtime is also supported for non-Docker verification.

## 1) Prerequisites

## 1.1 System Requirements
- OS: Windows 10/11, macOS, or Linux
- CPU: x64 (or Apple Silicon with Docker support)
- RAM: at least 8 GB (16 GB recommended for smoother model runtime)
- Disk: at least 12 GB free (Docker images + Ollama models + Python packages)
- Network: internet access for first-time downloads (Python deps, Docker images, model pull)

## 1.2 Required Software

### For Docker path
- Docker Desktop (Windows/macOS) or Docker Engine + Compose plugin (Linux)
- Verify:

```powershell
docker --version
docker compose version
```

### For non-Docker path
- Python 3.10+
- `pip`
- Ollama installed and accessible from shell
- Verify:

```powershell
python --version
pip --version
ollama --version
```

## 1.3 Port Requirements
- `8000` for the app
- `11434` for Ollama

If busy, stop conflicting services or change published ports in `docker-compose.yml`.

## 2) Project Files and Defaults

- Main knowledge source: `data/faq_knowledge.json`
- Vector index files: `data/vectorstore/index.faiss`, `data/vectorstore/meta.json`
- Default model: `qwen2.5:1.5b`
- Default local LLM endpoint: `http://localhost:11434/v1`
- Default Docker LLM endpoint: `http://ollama:11434/v1`

## 3) Option A: Docker Compose (Recommended)

This is the easiest path for reviewers.

## 3.1 Prepare environment file

```powershell
Copy-Item .env.docker.example .env.docker
```

Optional: review or edit `.env.docker` before startup.

## 3.2 Start with resilient script (recommended)

```powershell
.\scripts\dev-up.ps1
```

What this script does:
- ensures `.env.docker` exists,
- runs `docker compose up -d --build` with retry/backoff,
- pulls `qwen2.5:1.5b` inside `ollama` container with retry/backoff.

## 3.3 Manual Docker flow (alternative)

```powershell
docker compose up -d --build
docker compose exec ollama ollama pull qwen2.5:1.5b
```

## 3.4 Verify services

```powershell
docker compose ps
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/health/details
```

Expected:
- app container: `running`/`healthy`
- ollama container: `running`/`healthy`
- `/health.ready` should be `true`

## 3.5 Open the app

`http://localhost:8000/`

## 3.6 Useful Docker commands

```powershell
# Logs
docker compose logs -f app
docker compose logs -f ollama

# Stop
docker compose down

# Stop + remove volumes (will remove pulled models)
docker compose down -v
```

## 4) Option B: Local Python Runtime (Non-Docker)

Use this if you prefer direct local execution.

## 4.1 Create virtual environment and install dependencies

```powershell
cd F:\FAQ-Chatbot
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

## 4.2 Prepare environment

```powershell
Copy-Item .env.example .env
```

Ensure `.env` contains:
- `OPENAI_API_KEY=ollama`
- `OPENAI_BASE_URL=http://localhost:11434/v1`
- `CHAT_MODEL=qwen2.5:1.5b`

## 4.3 Start Ollama and pull model

```powershell
ollama serve
```

Open a second terminal:

```powershell
ollama pull qwen2.5:1.5b
```

## 4.4 Build vector index (if missing)

```powershell
python -m src.ingest
```

You should see index artifacts under `data/vectorstore/`.

## 4.5 Run API + UI

```powershell
uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload
```

Open:
`http://localhost:8000/`

## 4.6 Validate API

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/health/details
Invoke-RestMethod -Method Post -Uri http://localhost:8000/chat -ContentType "application/json" -Body '{"question":"What services do you provide?"}'
```

### What Success Looks Like

- `GET /health` returns:
  - `status` = `ok`
  - `ready` = `true`
- `GET /health/details` returns:
  - `ready` = `true`
  - `checks.vector_index_exists` = `true`
  - `checks.vector_meta_exists` = `true`
- In-scope question (example: "What services do you provide?"):
  - `fallback_triggered` = `false`
  - `answer_source` expected as `llm` (or grounded normal path)
- Out-of-scope question (example: legal/market/weather request):
  - `fallback_triggered` = `true`
  - `answer_source` expected as fallback path (`fallback_policy` or service-safe fallback)
- Retrieval active confirmation:
  - response includes non-empty `retrieval` list for normal query path
  - vector store checks in `/health/details` are true

## 5) First-Run Behavior You Should Expect

- First model pull can take time (network-dependent).
- First response can be slower due to model warm-up.
- Subsequent responses should be faster.

## 6) Common Issues and Fixes

## 6.1 `docker compose build` fails with EOF / registry errors
Cause: transient Docker Hub/network issue.
Fix:
- Retry with `./scripts/dev-up.ps1`
- Confirm internet/proxy/VPN settings
- Re-run after a short delay

## 6.2 `/chat` times out or returns fallback `llm_unavailable`
Cause: Ollama not running, model not pulled, or model overload.
Fix:
- Docker: `docker compose logs -f ollama`
- Local: ensure `ollama serve` is active
- Confirm model exists: `ollama list`
- Pull model again: `ollama pull qwen2.5:1.5b`

## 6.3 App health is degraded
Check:
- `GET /health/details`
- whether `data/vectorstore/index.faiss` and `data/vectorstore/meta.json` exist
Fix:
- Rebuild index: `python -m src.ingest`
- In Docker, optionally set `BUILD_INDEX_ON_START=true` in `.env.docker`

## 6.4 Port conflict on 8000 or 11434
Fix:
- Stop conflicting processes
- or adjust host-side ports in `docker-compose.yml`

## 6.5 Windows execution policy blocks script
Fix:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\dev-up.ps1
```

## 7) Reviewer Quick Path (Minimum Steps)

```powershell
Copy-Item .env.docker.example .env.docker
.\scripts\dev-up.ps1
Invoke-RestMethod http://localhost:8000/health/details
```

Then open `http://localhost:8000/`.
