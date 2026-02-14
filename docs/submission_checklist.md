# Submission Checklist (Aligned with Task PDF)

Reference: `ARV. TestTask (Practical) - FAQ Chatbot - v1.1.pdf`

## Mandatory Deliverables

1. Runnable system
- [x] Source code included (`src/`)
- [x] Runnable API/UI (`src/api.py`, `src/ui/index.html`, `src/ui/app.js`, `src/ui/styles.css`)
- [x] Docker runtime provided (`Dockerfile`, `docker-compose.yml`, `scripts/dev-up.ps1`, `.env.docker.example`)
- [x] Repository delivery: includes all source files + Docker runtime + docs; no hosted demo (`README.md`, `docs/submission_checklist.md`, `docs/install_and_run.md`, `docs/architecture.md`, `docs/prompts.md`, `docs/faq_list.md`)

2. Knowledge source
- [x] Structured KB included (`data/faq_knowledge.json`)

3. Complete FAQ list (minimum 10) with final answers
- [x] Provided in `docs/faq_list.md`
- [x] Canonical answers in `data/faq_knowledge.json`

4. System architecture explanation (1-2 pages)
- [x] Provided in `docs/architecture.md`

5. Complete AI prompt documentation
- [x] Initial prompt baseline and evolution (`docs/prompts.md`)
- [x] Iterations/refinements v0->v3 (`docs/prompts.md`)
- [x] Purpose of each prompt element (`docs/prompts.md`)
- [x] Final production prompts mapped to code (`src/chatbot.py`, `docs/prompts.md`)

6. Installation and execution guide
- [x] Dependencies and setup (`requirements.txt`, `docs/install_and_run.md`)
- [x] Run instructions (Docker + local) (`docs/install_and_run.md`)
- [x] Health and validation checks (`docs/install_and_run.md`)

## Response Control / Hallucination Prevention

- [x] Answers grounded in KB via RAG retrieval (`src/retriever.py`, `src/vectorstore.py`, `src/chatbot.py`)
- [x] Deterministic fallback when confidence is insufficient (`src/chatbot.py`, `docs/prompts.md`)
- [x] No intended response generation beyond provided knowledge base (`data/faq_knowledge.json`, `src/chatbot.py`, `docs/architecture.md`)
