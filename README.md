# CiteRAG

CiteRAG answers questions over two public NIST AI risk-management PDFs (112 physical pages, 149 chunks) by combining exact `pgvector` cosine search and PostgreSQL English full-text search via Reciprocal Rank Fusion (RRF) with schema-constrained Gemini generation. Every response is gated by deterministic whitespace-normalized quote verification against the exact retrieved source chunks, returning an explicit refusal whenever evidence is weak or any proposed citation fails verification.

[Architecture](docs/architecture.md) · [Operate and deploy](docs/operations.md) · [Evaluation](eval/README.md) · [Answer key](eval/golden-review.md) · [Learn RAG](docs/learning-guide.md) · [Change history](CHANGELOG.md)

## Evaluation results

Measured on the frozen **n=30** assistant-authored development set (25 answerable, 5 unanswerable; answer key reviewed 2026-10-27; **not a held-out test set**) using Gemini 3.5 Flash-Lite + Gemini Embedding 2, 400/80-word chunks, `k=5`, `seed=42`.

| Dimension | Verified result | Scope / provenance |
|---|---|---|
| **Hybrid retrieval** | **88.00% Recall@5 · 0.7047 MRR@5** (0.705) | vs. Vector **88.00% / 0.6747** and Keyword **6.00% / 0.0800** (`n=25` answerable) |
| **Unanswerable refusals** | **5/5 (100%)** refused | All strategies; note Keyword refused all 30/30 queries via empty/weak retrieval |
| **Citation verification** | **45/45 (100%)** released quotes verified | 24 hybrid + 21 vector rechecked against source chunks; raw proposed validity **25/27 (92.59%)** hybrid / **24/27 (88.89%)** vector |
| **Supported positives** | **21/25** hybrid (0 errors) · **19/25** vector (1 timeout) | Application outcomes, **not correctness scores**; Keyword: **0/25** |
| **Automated verification** | **389 tests · 99.77% (99.8%)** backend branch coverage | Full CI (`177943e`): 346 backend/eval (24 PostgreSQL) + 38 React/Vitest + 5 Playwright E2E; GitHub Actions + Docker Compose |
| **Stack** | Python 3.12 · FastAPI · PostgreSQL 16 / `pgvector` | React / TypeScript (Vite) · Gemini API (OpenAI retained behind interfaces) |

## Architecture

```mermaid
flowchart LR
    A["Document Ingestion<br/>PyPDF pages · 400w/80w chunks"] --> B["PostgreSQL 16 + pgvector<br/>Cosine + English FTS"]
    Q["User Query"] --> C["Hybrid Retrieval<br/>pgvector + Keyword · RRF rank<br/>Component score gate"]
    B --> C
    C -->|"Empty / weak evidence"| R1["Explicit Refusal<br/>No LLM call"]
    C -->|"Eligible chunks"| D["Gemini Generation<br/>Strict JSON schema"]
    D --> E["Source-Chunk Citation Verifier<br/>Whitespace-normalized exact match"]
    E -->|"Any invalid quote<br/>or unsupported"| R2["Explicit Refusal<br/>Whole answer withheld"]
    E -->|"All quotes verified"| F["Cited Response<br/>Doc · physical page · quote"]
```

- **Ingestion & isolation:** Page-bound 400-word windows overlap by 80 words, preserving document SHA-256, physical PDF page, chunk index, and text offsets. Each index profile isolates its model, embedding dimensions (1536), and chunk settings. Writes are atomic and idempotent.
- **Hybrid retrieval & evidence gating:** Vector uses exact cosine distance in `pgvector`; keyword ranks passages by any word with PostgreSQL English `ts_rank`, and keeps a separate every-word `ts_rank_cd` score as evidence for answering; hybrid fuses candidates with RRF (`k=60`). RRF orders passages, while original cosine (`0.35`) and FTS (`0.05`) component scores determine answer eligibility.
- **Strict verification:** Retrieved passages are serialized as untrusted JSON data. The model must return `{answer, citations:[{doc_id,page,quote}], supported}`. Strict Pydantic validation and whitespace-normalized substring matching against the exact supplied chunks reject malformed or fabricated quotes; any single invalid citation withholds the entire answer.
- **Scope discipline:** No orchestration framework, OCR, job queue, extra database, uploads, conversation memory, or model tool loop. [Architecture](docs/architecture.md) covers design trade-offs.

## Quick start, tests, and evaluation

Prerequisites: Git and Docker Compose v2 (plus Python 3.12 + `uv` and Node 22+ to run test suites directly).

### 1-command local setup

```bash
cp .env.example .env && docker compose up --build --wait frontend
```

This starts the React UI (<http://localhost:8080>), FastAPI API and `/docs` (<http://localhost:8000>), and PostgreSQL 16 with `pgvector`, and runs Alembic migrations. The index starts empty and real providers stay disabled until configured.

To download the [two approved NIST PDFs](docs/corpus-reference.md) (112 physical pages) and index them with Gemini:

```bash
docker compose run --rm --user root --volume ./corpus:/app/corpus backend python scripts/download_corpus.py
```

Set your local provider configuration in untracked `.env` (keep keys out of Git and chat):

```dotenv
ENABLE_REAL_PROVIDERS=true
EMBEDDING_PROVIDER=gemini
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-local-key
GEMINI_CHAT_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=gemini-embedding-2
SEARCH_STRATEGY=vector
```

Then ingest once (identical PDF bytes and index settings are skipped, including renamed files):

```bash
docker compose up --wait backend
docker compose exec backend python -m app.ingest --path corpus/
```

For a keyless mechanics demo, explicitly set `EMBEDDING_PROVIDER=fake`, `LLM_PROVIDER=fake`, and `ENABLE_REAL_PROVIDERS=false`, then ingest with `--fake`. The fake LLM refuses by default; fake scores are mechanics checks, not semantic-quality evidence. OpenAI remains an explicit alternative behind the same provider interfaces with zero silent fallback.

### Run tests locally

```bash
# Backend + evaluation lint, format, strict mypy, tests, and golden schema validation (offline; no external sockets)
uv sync --frozen
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run pytest --cov=eval && uv run python -m eval.validate

# Frontend lint, typecheck, and Vitest component suite
cd frontend && npm ci --no-audit --no-fund && npm run lint && npm run typecheck && npm test
```

Without `TEST_DATABASE_URL`, 322 backend/eval unit tests run and 24 PostgreSQL integration tests are explicitly skipped (CI supplies a disposable `pgvector` database and runs all 346 backend/eval tests + 38 frontend + 5 Playwright E2E checks = 389 total). See [docs/operations.md](docs/operations.md) for the full CI and Compose verification commands.

### Reproduce the evaluation

```bash
# Against an indexed local database (host uv preserves Git provenance; or via Compose below)
uv run python -m eval.run --strategy hybrid --k 5 --seed 42
docker compose exec backend python -m eval.run --strategy hybrid --k 5 --seed 42

# Keyless mechanics-only harness check (no external API calls)
uv run python -m eval.run --strategy hybrid --k 5 --seed 42 --fake
```

[eval/README.md](eval/README.md) documents full-strategy comparisons (`scripts/compare_strategies.py`), focused question subsets (`--question-ids`), retrieval-only runs (`--retrieval-only`), and the manual GitHub Actions workflow.

## Strategy comparison

Full end-to-end run from [eval/results/20261026_flashlite.md](eval/results/20261026_flashlite.md) (Gemini 3.5 Flash-Lite + Gemini Embedding 2, 400/80 words, `k=5`, `seed=42`; predates the separate [eight-question wording check](eval/results/20261027_wording-check.md)).

| Strategy | Recall@5 | MRR@5 | Raw quote validity | Correct negative refusals | Supported positives / 25 | Errors / 30 | p50 / p95 seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Vector | 88.00% | 0.6747 | 24/27 (88.89%) | 5/5 | 19 | 1 | 22.3214 / 133.3919 |
| Keyword | 6.00% | 0.0800 | N/A (0 proposals) | 5/5 | 0 | 0 | 0.0030 / 0.0042 |
| Hybrid | 88.00% | 0.7047 | 25/27 (92.59%) | 5/5 | 21 | 0 | 21.2743 / 58.1102 |

**Keyword search has changed since this run.** It now ranks passages by any word of the question, and its retrieval on the same set went from 6.00% to 94.00% Recall@5 (MRR@5 0.0800 to 0.7760). Hybrid has not been rerun with real embeddings yet, so its row above still describes the old version. [Record and limits](eval/results/20261225_any-word-keyword/README.md).

Original per-strategy JSON/Markdown records, checksums, and earlier model attempts remain immutable under [eval/results/](eval/results/README.md).

## Error & failure analysis

All categories below come directly from the 90 per-question records in [eval/results/20261026_flashlite/](eval/results/20261026_flashlite/README.md) (`answers-hybrid.json`, `answers-vector.json`, `answers-keyword.json`) and the separate 8-question follow-up in [eval/results/20261027_wording-check.md](eval/results/20261027_wording-check.md).

| Failure class | Observed cases (2026-10-26 `n=30` run) | Root cause & system behavior |
|---|---|---|
| **Lexical retrieval collapse (Keyword)** | 28/30 `no_retrieval`; 2/30 `weak_retrieval` (`q13`, `q16`); 0/25 supported | PostgreSQL `websearch_to_tsquery('english', query)` applies conjunctive `AND` across all non-stopword terms in natural-language questions. Only 2 queries matched any chunk, both below the provisional `0.05` FTS threshold, so 0 chat calls were made. |
| **Zero-recall retrieval misses** | 2/25 in both Hybrid & Vector (`q20`, `q21`) | `q21` missed GenAI p.15 in top-5 and refused (`model_unsupported`). `q20` missed canonical GenAI p.13, yet both strategies retrieved GenAI p.41 (which also discusses synthetic training data and model collapse) and returned a verified cited answer — illustrating that single canonical gold pages are not exhaustive of every valid corpus passage. |
| **Partial multi-page recall** | 2/25 in both Hybrid & Vector (`q16`, `q26`) | `q26` (cross-document RMF p.22 + GenAI p.11) retrieved only GenAI p.11 (rank 4) and refused (`model_unsupported`). `q16` (RMF p.29 + p.33) retrieved p.33 only; hybrid's keyword match (`0.0125`) fused via RRF lifted p.33 from rank 4 (Vector, RR `0.25`) to rank 1 (Hybrid, RR `1.0`), accounting for the entire `+0.0300` MRR@5 delta (`0.6747` → `0.7047`). |
| **Ranking misses (in top-5, below rank 1)** | Hybrid: 9/25 (`q04, q09, q11, q12, q17` @2; `q06, q25` @3; `q26` @4; `q19` @5) | Gold passage entered context (supporting generation on 6/9 in hybrid), but lower rank reduced MRR@5 to `0.7047` (14/25 ranked #1; Vector had 13/25 ranked #1 with `q16` at rank 4). |
| **Citation-verifier refusals** | Hybrid: 2 (`q06`, `q12`); Vector: 3 (`q06`, `q12`, `q16`) | Even with the gold page retrieved, 5 invalid proposed quotes triggered 5 whole-answer refusals (`invalid_citations`), intentionally withholding valid partner quotes too (`q12`: 1/2 valid in hybrid, 2/3 in vector; `q16`: 1/2 in vector). Result: **45/45** released citations matched source chunks. |
| **Provider timeout (operational error)** | Vector: 1 (`q13`, `provider_timeout`) | Vector retrieved gold RMF p.23 at rank 1, then exhausted 3 attempts/backoff over `180.42 s`. Retained honestly as `1/30` error, not relabeled as a refusal. Hybrid answered `q13`. |
| **Semantic drift & refusal edge cases** | `q01` modality drift; `q30` false-premise boundary | **Provenance ≠ entailment:** Hybrid `q01` passed exact quote verification while strengthening source “should” to “must.” In the separate 8-question [wording check](eval/results/20261027_wording-check.md), Attempt 1 still drifted; Attempt 2 preserved “should” on `q01` in vector/hybrid but added refusals (`q08`/`q25` vector; `q20`/`q25` hybrid). On `q30` (retained as expected-refusal after 2026-10-27 review), Attempt 1 hybrid gave a cited voluntary-framework explanation (1/2 label disagreement) while Attempt 2 refused both negatives. |

## API and interface

![CiteRAG research workspace, real Flash-Lite response](docs/screenshots/citerag.png)

*Original model capture retained unedited with its observed `q01` wording drift (“should” → “must”); see the [focused wording check](eval/results/20261027_wording-check.md). A prompt rule is not a semantic guarantee.*

The React UI loads backend-owned query limits and defaults via `GET /config` and exposes question, strategy, and `k` controls with expandable quote cards linked to physical PDF pages. Credentials stay on the server.

`POST /search` returns scored chunks and citation metadata; `POST /ask` returns a cited answer or refusal. Both accept:

```json
{"query":"What should accompany accuracy measurements?","strategy":"vector","k":5}
```

`strategy` and `k` are optional and default to backend settings. `/ask` returns `supported`, `reason`, `mode`, verified `citations`, and raw `verification` (`proposed`/`valid`) counts. Errors use `{"error":{"code":"...","message":"..."}}`: `422` invalid input, `502` provider or malformed output, `503` unavailable database/configuration, `504` timeout/deadline. `/health` is process liveness.

## Checks and limits

Normal CI uses deterministic fakes and blocks external provider sockets (`pytest-socket`). It runs Ruff lint/format, strict `mypy`, backend + PostgreSQL tests (`>=85%` app coverage gate), React/Vitest component tests, Playwright Chromium tests, Docker builds, and live Compose ingestion/idempotency/search/answer smoke checks.

- **Evaluation boundaries:** The 30-question corpus benchmark is an assistant-authored development set (reviewed 2026-10-27), **not** an independent held-out evaluation. No LLM faithfulness judge is used; supported counts are not semantic-correctness scores. Quote matching proves provenance only, not claim entailment.
- **Model & retrieval limits:** Evidence thresholds (`cosine 0.35`, `FTS 0.05`) are provisional. Document passages are serialized as data rather than instructions, and no claim of model immunity to prompt injection is made. Real models can fail, refuse answerable questions, or alter modality wording despite a valid quote.
- **Ingestion & scale limits:** Extraction has no OCR and can lose table or multi-column layout. Word windows are not exact token budgets, and page boundaries can split context. Exact cosine search favors small-corpus determinism over large-scale ANN throughput. Concurrent ingestions can spend duplicate embedding quota before database deduplication.
- **Deployment scope:** Delivered for local Docker Compose or a private SSH-tunneled VM demo ([docs/operations.md](docs/operations.md)); no public hosted service, authentication, or multi-turn memory (M5) is part of this release.


## Licence

[MIT](LICENSE)
