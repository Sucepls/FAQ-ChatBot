# System Architecture (FAQ RAG Chatbot)

## 1) Scope and Knowledge Boundary

This chatbot is intentionally constrained to service-company FAQ topics:
- Service descriptions
- Pricing and package details
- Collaboration/engagement process
- Scheduling and operational questions
- Support, payment terms, and delivery ownership

Knowledge boundary:
- The only authoritative source is `data/faq_knowledge.json`.
- The model must not introduce facts outside retrieved KB evidence.
- Retrieval/generation use bilingual FAQ fields only:
  - EN path: `question_en`, `answer_en`
  - FA path: `question_fa`, `answer_fa`
- No external documents, tools, databases, or web sources are queried during answer generation.

This boundary is enforced by both prompt constraints and application-level fallback logic.

## 2) High-Level Architecture

1. Knowledge Base Layer (`data/faq_knowledge.json`)
- Structured bilingual records (EN/FA)
- Fields: `id`, `category`, `question_en`, `answer_en`, `question_fa`, `answer_fa`

2. Ingestion Layer (`src/ingest.py`)
- Transforms each FAQ into two retrieval documents (EN + FA)
- Generates embeddings via `sentence-transformers`
- Builds normalized FAISS index and metadata in `data/vectorstore/`

3. Retrieval Layer (`src/retriever.py`, `src/vectorstore.py`)
- Embeds user query
- Performs top-k FAISS similarity search
- Returns scored candidates
- Applies confidence threshold (`MIN_RETRIEVAL_SCORE`)

4. Language Control Layer (`src/language.py`)
- Detects user language (`fa` or `en`)
- Guides language-consistent answer generation

5. Generation + Policy Layer (`src/chatbot.py`)
- Uses production-grade strict prompts (`SYSTEM_PROMPT`, `USER_PROMPT_TEMPLATE`) grounded in retrieved context only
- If confidence is insufficient: deterministic safe fallback
- If model signals insufficiency (`FALLBACK`): deterministic safe fallback
- Appends consistent CTA while keeping response controlled

6. API + UI Layer (`src/api.py`, `src/ui/*`)
- Serves web UI and API endpoints
- Supports stream and non-stream chat responses
- Exposes health and diagnostics endpoints for operability

## 3) End-to-End Processing Flow

1. Receive question (`/chat` or `/chat/stream`)
2. Detect language
3. Retrieve top-k candidates from FAISS
4. Evaluate confidence gate
5. If low confidence: return safe fallback (no generation)
6. If confident: generate answer from retrieved context only
7. If model output is `FALLBACK` or fails: return safe fallback
8. Return answer + metadata (`answer_source`, `fallback_triggered`, retrieval trace)

## 4) RAG Design Rationale

- Structured FAQ KB is auditable and stable.
- Local embeddings + FAISS keep retrieval lightweight and reproducible.
- Confidence gate reduces hallucinations before generation.
- Prompt constraints plus deterministic fallback create predictable behavior for real users.
- Retrieval context is sent with `faq_id/category/lang` tags to improve grounded answer quality.

## 4.1) Chunking Strategy

- Each FAQ entry is treated as a single chunk per language variant (one EN chunk and one FA chunk).
- No further chunk splitting is used because each FAQ item is already short, atomic, and semantically self-contained.
- This avoids context fragmentation and preserves answer consistency for policy-sensitive FAQ responses.

## 5) Fallback Strategy (Core Evaluation Criterion)

Fallback is triggered when:
- Retrieval confidence is below threshold
- LLM is unavailable or misconfigured
- LLM returns `FALLBACK` token

Fallback properties:
- Clear and professional
- Non-misleading
- Language-aligned (FA/EN)
- Consistent across endpoints

Concrete out-of-scope examples:
- "What is the weather in Tehran tomorrow?"
- "Compare your company with [competitor] in market share."
- "Can you give legal advice for contract termination?"

For these cases, deterministic fallback is returned and no grounded answer generation is performed.

## 6) Reproducibility and Reviewability

- Configurable via `.env` / `.env.docker`
- Rebuild index with one command: `python -m src.ingest`
- Docker path for low-friction setup: `docker compose` + `scripts/dev-up.ps1`
- Tests available under `tests/` for key behaviors
