# Release evidence checkpoint (December 2026)

This is an **evidence checkpoint** for the revision below. It is not a published release, and it doesn't change what the October 2026 `v1.0.0` tag contains. A future release should point to a tag at a verified revision and repeat these checks on it.

## Revision and CI

- Verified commit: `dea639044df914599b2481fe335ca9bb083d3035` on `main` (2026-12-23), which includes the browser demo story ([#51](https://github.com/The-Null-Catchers/DocMind/pull/51)), the storage-link fix ([#50](https://github.com/The-Null-Catchers/DocMind/pull/50)), the clean-checkout documentation ([#49](https://github.com/The-Null-Catchers/DocMind/pull/49)) and the web-image CSS fix ([#46](https://github.com/The-Null-Catchers/DocMind/pull/46)).
- [CI run 51268011548](https://github.com/The-Null-Catchers/DocMind/actions/runs/51268011548) passed all four jobs: `api`, `web`, `docker` and `flutter`.
- Artifacts from that run (GitHub Actions retention applies; the evaluation report expires 2027-03-23, the others 2027-01-06):
  - `docmind-rag-evaluation-51268011548-1`: `rag-evaluation.json`, the retrieval evaluation report.
  - `docmind-portfolio-51268011548-1`: the browser recording, citation and table screenshots, OCR and extraction JSON, the exported Markdown answer, and `portfolio-manifest.json`, which records the revision, providers, OCR engine and fixture hashes.
  - `docmind-android-release-249`: the release APK built by the `flutter` job.
- Durable copies in the repository: the [61-second recording](demo/docmind-demo-run.mp4) and [six screenshots](demo/screenshots/), each captured at a revision named in the README.

## Configuration and fixtures

The evidence uses the defaults in `.env.example`, as recorded in the CI manifest:

| Setting | Value |
|---|---|
| LLM provider | `mock` (deterministic, quotes retrieved text) |
| Embedding provider | `hash` |
| Reranker | `none` |
| OCR | Tesseract 5.5.0, languages `ara+eng` |
| Storage | MinIO, signed links via `S3_PUBLIC_ENDPOINT_URL` |

Synthetic fixtures in `apps/web/e2e/fixtures`, with SHA-256 hashes from the manifest:

| File | SHA-256 |
|---|---|
| `atlas-scan.pdf` | `b9f2d4d6dc015220a2da438ccc012fc0a1ada7d47287b370177d16fa20de716f` |
| `project-budgets.csv` | `96e1ee2fef4cd6b6727803ee15fa906d000194096f27b5355c12fb467ba34ddd` |
| `atlas-record.txt` | `e4258e78e286be604f794a326d763705748bc73741740fd7d5d172f006ff4971` |

## Results

- API tests: 73 passed.
- Browser tests: 2 of 2 passed. They cover the English critical flow and the [demo story](portfolio-demo.md#the-story), including the Markdown export with its page 2 citation.
- Retrieval evaluation, 16 cases (8 cross-language) on the synthetic benchmark:

| Metric | Value |
|---|---|
| Retrieval accuracy | 1.000 |
| Citation accuracy | 1.000 |
| Supported citation rate | 1.000 |
| Cross-language citation rate | 1.000 |
| Unsupported claim rate | 0.000 |
| MRR | 1.000 |
| Source coverage | 1.000 |
| Workspace isolation | 1.000 |

## Timing

These numbers describe this test workload on this hardware. They are not production latency or throughput figures.

| Workload | Hardware | Method | Time |
|---|---|---|---|
| English critical flow (register, upload a one-page PDF, wait for processing, ask, open the source, Explain) | GitHub-hosted `ubuntu-24.04` runner, image 20261129.29.1 | Playwright reported duration, CI run above | 6.6 s |
| Demo story (upload and OCR a two-page scan, Arabic question, citation, CSV table, Markdown export, JSON extraction, isolation and abstention checks) | same runner | same | 11.3 s |
| Both browser tests, 2 workers | same runner | same | 12.1 s |
| API test suite | same runner, Python 3.12.16 | pytest reported duration | 14.3 s |
| Whole `docker` job (image builds, stack start, browser tests) | same runner | job start to completion | 3 min 31 s |

On a laptop (Intel Core i5-1035G1, 8 threads, 15 GB RAM, rootless Podman 6.2.1) the same browser tests took 9 to 15 s for the critical flow and 12 to 21 s for the demo story across the runs made on 2026-12-22 and 2026-12-23, excluding the slowed-down recording runs.

## Prerequisites and reproduction

Docker with Compose v2 (or rootless Podman), Node 22 for the browser tests and Python 3.12 for the evaluation. Follow [Run locally](../README.md#run-locally) and the [demo instructions](portfolio-demo.md). On 2026-12-23 a fresh clone of `7be0972` reproduced the stack, both browser tests and the evaluation by following those documents alone, and the gaps it found were fixed in [#49](https://github.com/The-Null-Catchers/DocMind/pull/49).

## Limits

- The results apply to the synthetic fixtures and the deterministic mock and hash providers. They say nothing about a real LLM's answer quality, production latency, or arbitrary scanned documents.
- The timings come from single runs, not repeated benchmarks, and include test setup.
- `v1.0.0` (October 4, 2026) predates this work. Don't attach this evidence to that tag.
- See [Tests and limits](../README.md#tests-and-limits) for the product's known limits.
