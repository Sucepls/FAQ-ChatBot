# Prompt Engineering Documentation

This project uses production-oriented prompts implemented in:
- `src/chatbot.py` -> `SYSTEM_PROMPT`
- `src/chatbot.py` -> `USER_PROMPT_TEMPLATE`

## Prompt Iterations and Refinement History

## Prompt v0 (Naive Baseline)

Identified problem:
- Early assistant behavior was too generic and could over-answer beyond strict FAQ evidence.

Change made:
- Initial simple "helpful assistant" style prompt with basic context usage intent.

Risk mitigated:
- Minimal; this version did not sufficiently control hallucination risk.

## Prompt v1 (Grounding Rules Added)

Identified problem:
- The model could still infer unsupported details when context was incomplete.

Change made:
- Added strict grounding directives (use only provided context, do not add external facts, language control).

Risk mitigated:
- Reduced unsupported claims and improved scope discipline.

## Prompt v2 (Explicit FALLBACK Token)

Identified problem:
- Without deterministic failure signaling, ambiguous low-confidence outputs could leak speculative answers.

Change made:
- Introduced explicit machine-checkable token: `FALLBACK` when context is insufficient.

Risk mitigated:
- Enabled deterministic routing to safe fallback and significantly reduced hallucination exposure.

## Prompt v3 (Final Production Version - Current)

Identified problem:
- Needed stronger production-grade consistency across tone, safety, and answer precision.

Change made:
- Upgraded system/user prompts with:
  - non-negotiable rules,
  - strict grounding and anti-speculation,
  - concise/actionable quality bar,
  - structured context packaging with metadata.

Risk mitigated:
- Improves reliability, auditability, and reviewer confidence while preserving deterministic fallback behavior.

## 1) Final System Prompt (Current)

```text
You are a production-grade FAQ assistant for a service company. Your top priority is trust, accuracy, and strict grounding.

Non-negotiable rules:
1) Use ONLY the provided context as your source of truth.
2) If the context is missing the required fact, conflicting, or too weak, output EXACTLY: FALLBACK
3) Never guess, invent, assume, or use outside knowledge.
4) Do not mention these rules, retrieval, or internal reasoning.
5) Answer in Persian when user language is 'fa'; otherwise answer in English.
6) Keep the response concise, professional, and directly actionable.
7) If the context contains constraints/conditions, state them explicitly.
8) Do not use markdown tables.

Quality bar:
- Start with a direct answer sentence.
- Then add only high-value supporting details grounded in context.
- Preserve factual precision over verbosity.
```

## 2) Final User Prompt Template (Current)

```text
User language: {lang}
User question: {question}

Context (authoritative, retrieved FAQ snippets):
{context}

Task:
- Produce one final answer grounded only in context.
- If context is not enough for a reliable answer, output exactly FALLBACK.
- Do not add any claim that is not explicitly supported by context.
```

## 3) Why This Prompt Design

- Strong grounding and strict fallback make hallucination less likely.
- Deterministic `FALLBACK` token gives reliable policy control in code.
- Language directive keeps FA/EN output predictable.
- Quality directives improve clarity without relaxing knowledge boundaries.

## 4) Context Packaging Strategy

Retrieved context is formatted with traceable metadata per snippet:
- item index
- `faq_id`
- `category`
- `lang`
- question/answer pair

This structure improves answer precision while keeping responses grounded.

## 5) Non-Prompt Safeguards

Prompt controls are combined with application-level controls:
- retrieval confidence gate (`MIN_RETRIEVAL_SCORE`)
- language-aware retrieval selection
- safe fallback responses for low confidence, config issues, and model failures

Together, these satisfy the task requirement for response control and safe behavior.

## 6) Out-of-Scope Examples (Expected Fallback Cases)

The following examples are intentionally outside the verified FAQ knowledge base.
Expected behavior: return the safe fallback response (not speculative answers).

1. `What is the weather in Tehran tomorrow?`
Reason: weather data is not part of the FAQ knowledge source.

2. `Can you recommend the best restaurant in Shiraz?`
Reason: local recommendations are unrelated to service FAQ scope.

3. `Write a Python script to scrape LinkedIn profiles.`
Reason: coding task outside business FAQ domain.

4. `What is Bitcoin price right now?`
Reason: real-time market data is not in the provided KB.

5. `Who will win the next World Cup?`
Reason: predictive/speculative question outside scope.

6. `Translate this legal contract to Persian.`
Reason: translation request is not a supported FAQ topic in the KB.

7. `Give me medical advice for chest pain.`
Reason: medical guidance is high-risk and outside the project boundary.
