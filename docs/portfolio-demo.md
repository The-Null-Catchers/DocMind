# DocMind bilingual portfolio demo

The [demo fixtures](../apps/web/e2e/fixtures) contain synthetic data. The two-page PDF is raster-only. Page 1 covers an unrelated archive policy, and page 2 gives the Atlas budget in Arabic. The CSV compares Atlas and Cedar. The text record supplies typed fields for structured extraction.

## The story

**User:** a project coordinator in a bilingual Arabic and English office. All names, documents and figures here are invented.

**Problem:** before a budget review, the coordinator has to confirm the approved budget for Project Atlas. The figure is in a scanned two-page Arabic memo with no text layer, and the review needs the source, not just the number.

**Walkthrough:**

1. Upload `atlas-scan.pdf` to the project library. DocMind runs OCR and indexes each page.
2. Ask in Arabic, "What is the approved budget for Project ATLAS?" (the exact Arabic question is in `apps/web/e2e/portfolio.spec.ts`).
3. The answer quotes 42000 ILS and cites page 2. Opening the source jumps the viewer to page 2, where the figure appears.
4. Cross-check against the project budget spreadsheet (`project-budgets.csv`): its table shows Atlas Q1 at 42000.
5. On the Exports page, export the conversation as Markdown.

**Saved result:** a Markdown file holding the question, the answer and its source: the document, page 2 and the quoted Arabic sentence. It can be filed with the review notes and checked later against the original scan. The test saves it as `portfolio-saved-answer.md` in the CI artifact and checks that the page 2 citation and 42000 survive the export.

The same test also checks what the coordinator should be able to rely on but doesn't see on screen: structured JSON extraction of the Atlas record, a refusal to mix documents from another workspace, and an explicit "no support" answer with no citations when the documents don't contain the answer.

## Run the browser scenario

Start the Compose stack as described in the [README](../README.md), using the default mock LLM, hash embeddings and Tesseract with Arabic and English language data. Wait until `http://localhost:8000/ready` returns HTTP 200. Then run the scenario with Node 22, as CI does. On newer Node releases the Chromium install for the pinned Playwright 1.51.1 can hang while unpacking and still exit successfully, leaving an incomplete browser.

```sh
cd apps/web
npm ci
npm install --no-save --package-lock=false @playwright/test@1.51.1
npx playwright install chromium
npx playwright test e2e/portfolio.spec.ts
```

`npx playwright test` without a file name also runs the English critical-flow test, as CI does. The scenario creates a disposable account and workspaces. Use a local or test instance. Set `WEB_BASE_URL` and `API_BASE_URL` (for example `http://localhost:8010/api/v1`) if your instance uses different ports.

The automated walkthrough uploads the scan through the library, waits for processing, checks that OCR recovered Arabic text and the value `42000`, asks an Arabic question, and follows the citation to page 2. It then verifies the CSV rows, exports the conversation as Markdown and checks that the page 2 citation survives, checks JSON extraction of the Atlas record against the expected values and page reference, rejects a cross-workspace document selection, and checks explicit abstention with no citations in a populated workspace with unrelated documents and in an empty workspace.

The Docker CI job uploads a browser recording, citation and table screenshots, the exported Markdown answer, and the validated JSON output as a workflow artifact tied to the tested revision. The run exercises real OCR and retrieval. The mock answer provider quotes retrieved text. The walkthrough measures OCR, retrieval and citation navigation with the supplied files.

Newly processed documents index each page separately so citations can name the page that holds the quoted text. Reprocess older documents and ask the question again to refresh their page references.

### Repeatable retrieval evaluation

Run the benchmark from the repository root with Python 3.12. It needs no
running services:

```sh
python3.12 -m venv .venv && . .venv/bin/activate
pip install -e 'services/api[dev]'
python scripts/evaluate_rag.py
```

The benchmark uses synthetic text, the hash embedder, and the
grounded mock answer provider. Retrieval coverage and citation accuracy
match both document and page. The Atlas fixture contains two pages under one
document ID. The supported citation rate also counts answerable cases that
returned no expected citation. The unsupported case requires an explicit abstention and zero
citations. The results measure this fixture and provider configuration.

The Atlas benchmark requires the budget question in English to cite page 2
and the training question in Arabic to cite page 3. The lexical scorer
recognizes a small Arabic–English vocabulary for budget and training
and ignores common question words when other query terms are present.
Exact-phrase search still matches the supplied phrase literally.

The benchmark checks abstention in both an empty workspace and a populated
workspace with unrelated documents. When the deterministic mock uses hash
embeddings, source selection requires positive lexical overlap. This protects
against hash collisions. A shared term alone does not establish that a claim
is supported, and other provider combinations keep their existing behavior.
