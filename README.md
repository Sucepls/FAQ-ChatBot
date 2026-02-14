# FAQ Chatbot (RAG)

This project is a production-oriented FAQ assistant for a service company.  
It reduces repetitive manual support by answering common questions about services, pricing, process, scheduling, and support.

The system is a **Retrieval-Augmented Generation (RAG) FAQ chatbot**:
- retrieve from a fixed FAQ knowledge base,
- generate responses grounded in retrieved content only,
- fallback safely when confidence is insufficient.

## Knowledge Boundary

- Answers are strictly limited to the provided knowledge base in `data/faq_knowledge.json`.
- No external web lookup, tools, or third-party documents are used at inference time.
- Out-of-scope requests are handled by deterministic safe fallback behavior.

## Delivery

- This submission provides a runnable system as a repository delivery: source code + Docker Compose runtime.
- Reviewers can run the project locally using either Docker (`docker-compose.yml`) or local Python execution.
- A hosted live demo is not provided because the system is intentionally designed around local LLM runtime (Ollama) for reproducibility and controlled evaluation.

## Quick Start (Reviewer Path)

## Docker (recommended)

```powershell
Copy-Item .env.docker.example .env.docker
.\scripts\dev-up.ps1
Invoke-RestMethod http://localhost:8000/health/details
```

Open: `http://localhost:8000/`

## Local Python (brief)

```powershell
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m src.ingest
uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload
```

## Documentation Map

- Knowledge base: `data/faq_knowledge.json`
- Architecture: `docs/architecture.md`
- Prompt engineering: `docs/prompts.md`
- Installation & execution: `docs/install_and_run.md`

## Safety Note

Out-of-scope, low-confidence, or unsupported queries return a professional safe fallback response rather than speculative generation.
