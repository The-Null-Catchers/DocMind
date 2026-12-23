# DocMind

**DocMind** is a production-oriented AI document workspace for turning private files into searchable, citation-grounded knowledge. It is designed as a real SaaS product rather than a PDF-chat demo: users can organize documents into workspaces, search semantically and lexically, chat across one or many sources, inspect page-level citations, generate summaries, notes, flashcards and quizzes, compare documents, and extract structured data.

> Current status: production-oriented, portfolio-ready application with end-to-end ingestion/RAG, citation-grounded document chat, structured extraction and table Q&A, web and Flutter clients, exports, collaboration, session/security hardening, deterministic evaluation, Docker, and green CI. Provider adapters remain replaceable so hosted or local AI providers can be swapped without changing product architecture.

## Product highlights

- Multi-tenant **personal and shared workspaces** with owner/admin/editor/viewer authorization.
- PDF, DOCX, PPTX, TXT, Markdown, CSV and image ingestion.
- **Scanned PDF/image OCR** through a provider interface; local Tesseract supports Arabic + English.
- Structure-aware chunking that preserves page ranges, sections and source metadata.
- Hybrid retrieval that combines deterministic/semantic embeddings with exact/keyword signals.
- PostgreSQL + **pgvector HNSW** production path and deterministic SQLite test path.
- Grounded RAG with source IDs, citation validation, page-level deep links and unsupported-answer handling.
- Streaming-compatible conversation API and persistent message/citation records.
- Summaries, notes, collections, saved prompts, document comparison and schema-validated extraction.
- Extraction schemas must be self-contained: local `$defs`/fragment references work, while unresolved external HTTP/file references return a validation error without being fetched.
- Flashcards with SM-2 scheduling, quizzes and source-linked study content.
- English + Arabic product architecture, RTL web switching and Arabic OCR configuration.
- Privacy-conscious admin aggregates, usage/entitlement architecture, audit logs and session management.
- S3-compatible object storage (MinIO locally), Redis/Celery queues, Docker Compose and optional Ollama.
- No paid AI credentials required for development or CI.

## Architecture

```mermaid
flowchart LR
  W[Next.js Web] --> API[FastAPI /api/v1]
  M[Flutter Mobile] --> API
  API --> PG[(PostgreSQL + pgvector)]
  API --> R[(Redis)]
  API --> S3[(S3 / MinIO)]
  API --> Q[Celery queues]
  Q --> WK[AI / document workers]
  WK --> OCR[OCR provider]
  WK --> PARSE[Parsers]
  WK --> EMB[Embedding provider]
  WK --> PG
  WK --> S3
  API --> LLM[LLM provider]
```

See [`docs/architecture.md`](docs/architecture.md) and [`docs/rag.md`](docs/rag.md) for the detailed flow.

## Monorepo

```text
apps/
  web/                 Next.js + TypeScript + Tailwind workspace
  mobile/              Flutter + Riverpod + GoRouter client
services/
  api/                 FastAPI, SQLAlchemy, AI/RAG domain services
  worker/              Worker service entrypoint/reference
scripts/               Demo seeding and deterministic RAG evaluation
docs/                  Architecture, RAG, OCR, citations, security, deployment
.github/workflows/      CI for API, web and Flutter
Dockerfile.api
Dockerfile.worker
Dockerfile.web
docker-compose.yml
```

## Run locally

### Docker — recommended

Prerequisites: Docker with Compose v2 (rootless Podman with `docker compose` also works), Node 22 for the browser tests, and Python 3.12 for the retrieval evaluation.

```bash
cp .env.example .env
docker compose up -d --build
curl -fsS http://localhost:8000/ready   # wait until this returns HTTP 200 before running tests
```

The first build takes several minutes. If port 8000 is already taken, publish the API on another port with an override file, then use `http://localhost:8010` wherever this README says port 8000:

```yaml
# docker-compose.override.yml
services:
  api:
    ports: !override ["8010:8000"]
  web:
    build:
      args: {NEXT_PUBLIC_API_URL: http://localhost:8010/api/v1}
```

Set `PUBLIC_API_URL=http://localhost:8010` in `.env` as well.

Services:

- Web: `http://localhost:3000`
- API: `http://localhost:8000`
- OpenAPI: `http://localhost:8000/docs`
- MinIO console: `http://localhost:9001`

The default `.env.example` uses deterministic mock/hash AI so the application runs without paid credentials.

### Fully local AI

```bash
# update .env
AI_MODE=local
LLM_PROVIDER=ollama
EMBEDDING_PROVIDER=ollama

docker compose --profile local-ai up -d --build
# then pull your configured models inside Ollama
```

See [`docs/local-ai.md`](docs/local-ai.md).

## Bilingual portfolio demo

The [synthetic demo](docs/portfolio-demo.md) follows one story: a project coordinator confirms a budget from a scanned Arabic memo, follows the page citation, cross-checks it against a spreadsheet, and saves the cited answer as a Markdown export.

A [61-second recording](docs/demo/docmind-demo-run.mp4) of both browser tests shows an English question answered with a page citation, then an Arabic question about a scanned document citing page 2 and a CSV table. Title cards name what the same tests check without showing it (JSON extraction, the no-support answer, the cross-workspace refusal). It was recorded on 2026-12-22 at `3601bb2` (the web-image CSS fix, merged to main as `b1c44cf` with the same tree) in Chromium 159 against the Docker Compose stack under rootless Podman, with the deterministic mock providers. All accounts and documents are synthetic, and every frame was reviewed. `E2E_RECORD=1 npx playwright test` in `apps/web` records it again (local only).

Screenshots from the same two tests, captured on 2026-12-22 at `14bd6db` in Chromium 159 (1280×720) with synthetic data. `E2E_SCREENSHOTS=<dir> npx playwright test` in `apps/web` captures them again (local only).

| | |
|---|---|
| ![Documents list with the uploaded PDF processed and Ready](docs/demo/screenshots/01-documents-ready.png) | ![Answer citing page 1, with the cited passage highlighted in the viewer](docs/demo/screenshots/02-cited-answer.png) |
| Upload finished: the PDF is processed and Ready. | The answer cites page 1; opening the source highlights the passage. |
| ![Explain on a selected passage, verified against page 1](docs/demo/screenshots/03-explain-verified.png) | ![Arabic question about a scanned PDF, citing page 2](docs/demo/screenshots/04-arabic-scan-citation.png) |
| Explain on a selection is verified against page 1. | An Arabic question about an OCR-scanned PDF cites page 2. |
| ![CSV budget table extracted as rows](docs/demo/screenshots/05-budget-table.png) | ![Exports page with the Arabic conversation exported as Markdown](docs/demo/screenshots/06-saved-export.png) |
| A CSV budget table extracted as rows. | The saved result: the conversation, with its page 2 citation, exported as Markdown (captured 2026-12-23). |

## API development

```bash
cd services/api
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
alembic upgrade head
uvicorn app.main:app --reload
```

Run tests:

```bash
pytest
```

The test suite uses SQLite and deterministic fake providers. External AI services are never required.

## Web development

```bash
cd apps/web
npm install
npm run dev
npm run typecheck
npm test
npm run build
```

The web workspace includes a desktop sidebar, command palette, dark mode, RTL switching, document library and a resizable document/AI/citation experience.

## Mobile development

The repository contains the Flutter application source. If native folders are not yet generated on a new clone, run:

```bash
cd apps/mobile
flutter create . --platforms=android,ios --org com.docmind --project-name docmind
flutter pub get
flutter analyze
flutter test
flutter run
```

CI performs the same platform bootstrap before building debug APK/AAB artifacts, so no signing credentials are required for CI validation.

## Document processing

```text
UPLOADED
  → VALIDATING
  → PARSING
  → OCR (when needed)
  → PAGE EXTRACTION
  → CLEANING / STRUCTURE-AWARE CHUNKING
  → EMBEDDING
  → INDEXING
  → READY
```

Each stage is retryable and tracked. Derived pages/chunks/embeddings are rebuilt idempotently, preventing duplicate vectors after retries.

## RAG and citations

```mermaid
flowchart LR
  Q[Question] --> E[Query embedding]
  E --> H[Workspace-scoped hybrid retrieval]
  H --> RR[Optional reranker]
  RR --> C[Context builder]
  C --> L[LLM]
  L --> V[Citation validator]
  V --> A[Grounded answer + page links]
```

DocMind never trusts arbitrary citation text emitted by a model. Source markers are resolved only against the actual retrieval set. Unknown source IDs are removed, and answers that fail to cite retrieved sources are flagged rather than silently presented as grounded.

## Evaluation

```bash
python scripts/evaluate_rag.py --report evidence/rag-evaluation.json
```

The evaluator uses synthetic, redistributable bilingual content and reports:

```text
retrieval_accuracy
citation_accuracy
supported_citation_rate
cross_language_citation_rate
unsupported_claim_rate
mrr
source_coverage
workspace_isolation
evaluated_cases
```

Coverage includes English, Arabic, mixed/cross-language retrieval, exact-phrase lookup, contradictory multi-document retrieval, unsupported/no-source behavior, and workspace-isolation canaries. Six held-out cross-language cases ask English questions about Arabic pages and Arabic questions about English pages without a shared Latin name. With `--report`, the evaluator writes a JSON record of the revision, dataset SHA-256, providers, metrics and per-case citations; CI keeps it as the `docmind-rag-evaluation-*` artifact.

See [`docs/rag.md`](docs/rag.md) for methodology.

## Security model

- Workspace role checks are server-side.
- Retrieval has a mandatory workspace predicate at the service boundary.
- Object access is permission-checked and S3 URLs are short-lived signed URLs.
- Refresh tokens are hashed, stored per device session and rotated on use.
- Passwords use Argon2.
- Uploads validate size/MIME/extension and expose a malware-scanning integration hook in the architecture.
- User documents are private by default.
- Document deletion cascades derived pages/chunks/embeddings and removes object-storage data.
- Account deletion cleans up owned-workspace object data before SQL cascades.
- Platform admin endpoints return aggregate health/usage data rather than arbitrary private document contents.

Read [`docs/security.md`](docs/security.md).

## Provider abstractions

The AI layer exposes replaceable interfaces for:

- `LLMProvider`
- `EmbeddingProvider`
- `OCRProvider`
- `RerankerProvider`

The repository includes deterministic hash embeddings and mock grounded generation for tests, Ollama adapters for local use, and environment configuration points for hosted providers.

## Queues

Production workers are separated by routing key:

- `document-processing`
- `ocr`
- `embedding`
- `ai`
- `exports`
- `notifications`

Workers acknowledge late, retry with backoff and expose job state in the database for admin visibility.

## CI

GitHub Actions validates:

- Python compile/lint/type/test + RAG security tests
- Next.js lint/type/test/build
- Flutter analyze/test/debug APK/debug AAB

No paid provider keys are used.

## Tests and limits

| Check | Covers |
| --- | --- |
| `pytest` (services/api) | Auth and sessions, workspace and library security, retrieval never crossing workspaces, citations, processing retries without duplicate chunks, extraction, exports |
| `scripts/evaluate_rag.py` | The retrieval and citation gate on synthetic English, Arabic and cross-language cases, abstention and isolation canaries; the report records revision, dataset hash and providers |
| Playwright (`apps/web/e2e`) | The grounded document workflow, and the portfolio demo: Arabic scan OCR, page citations, a table, JSON extraction, abstention and a cross-workspace request refused |
| Flutter | Analyze, unit tests and release builds |

All of these run in CI with deterministic providers and no paid keys. Limits: metrics describe DocMind's pipeline with hash embeddings and a mock generator, not the quality of a real model; cross-language matching relies on a lexical glossary; the integrations listed below are not built; no license has been chosen. The [case study](docs/case-study.md) explains two design decisions and a cross-language citation failure.

## Documentation

- [Engineering case study](docs/case-study.md)
- [Architecture](docs/architecture.md)
- [RAG](docs/rag.md)
- [Document processing](docs/document-processing.md)
- [Citations](docs/citations.md)
- [OCR](docs/ocr.md)
- [Security](docs/security.md)
- [Local AI](docs/local-ai.md)
- [Deployment](docs/deployment.md)
- [Release evidence, December 2026](docs/release-evidence-20261223.md)

## Remaining production integrations

The core product is implemented. Deployment-specific integrations that can be added without replacing the existing architecture include provider-specific hosted LLM/embedding adapters, push delivery providers, billing-provider wiring, malware-scanner integration, richer bounding-box extraction, and advanced learned rerankers.

## License

DocMind is licensed under the [GNU Affero General Public License v3.0](LICENSE) (`AGPL-3.0-only`), covering the API, worker, web app and mobile app in this repository. If you run a modified version as a network service, the AGPL requires you to offer its users the corresponding source.

The API uses [PyMuPDF](https://pymupdf.readthedocs.io/) to render PDF pages for OCR and to write PDF exports. PyMuPDF is itself available under the AGPL-3.0 (or a commercial license from Artifex), which is one reason this project uses the AGPL. Other dependencies keep their own licenses.

All commits are by the repository owner; some carry a `Co-Authored-By` trailer for the AI assistant used to write them.

## Portfolio roadmap

See the [repository-specific portfolio roadmap](PORTFOLIO_ROADMAP.md) for priorities, acceptance criteria, demo scope, and release evidence. This complements the existing implementation and status documentation.
