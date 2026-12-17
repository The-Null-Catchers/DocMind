# RAG architecture

DocMind treats retrieval and citations as product-critical infrastructure rather than prompt decoration.

```mermaid
flowchart LR
  Upload --> Parse --> Chunk --> Embed --> Index[(pgvector)]
  Q[Question] --> QE[Query embedding]
  QE --> Hybrid[Hybrid search]
  Hybrid --> Rerank[Rerank]
  Rerank --> Context[Context construction]
  Context --> LLM
  LLM --> Citation[Validate citation IDs]
  Citation --> Answer
```

## Chunking

Chunks are built from pages, headings and paragraphs. Defaults are 650 approximate tokens with 100 tokens of paragraph-aware overlap. The chunk record keeps document ID, workspace ID, chunk index, page start/end, section title, token count and metadata.

## Embeddings

`EmbeddingProvider` is replaceable. CI uses deterministic feature hashing; local AI can use Ollama. Each embedding records provider, model and dimension so re-embedding is explicit when a model changes.

## Hybrid retrieval

Retrieval combines semantic similarity and keyword overlap. Exact phrase mode is supported. Production pgvector stores a native vector column with an HNSW cosine index; the portable JSON representation keeps deterministic SQLite tests possible. All candidate selection is workspace-scoped before ranking.

### Arabic/English keyword bridge

Feature-hash embeddings (the default for CI and the demo) carry no meaning across languages, so an English question about an Arabic page has to be matched by the keyword side. `app/services/lexicon.py` normalizes both texts before comparing them:

1. Spelling: case folding, Arabic diacritics and tatweel removed, and alef, yaa and taa marbuta variants unified.
2. Surface forms: common Arabic proclitics (wa-, fa-, bi-, li-, ka-, the article al- and lil-) and light English inflections are stripped, keeping stems of at least three letters.
3. Concepts: `app/services/bilingual_glossary.py` maps English and Arabic forms of general document vocabulary (money, agreements, dates and months, organizations, places, activities) to a shared concept.

The keyword score is the share of the question's content concepts that appear in the chunk. On Postgres, the lexical candidate query searches for every spelling of each concept in both languages.

This is a lexical bridge, not semantic understanding. A word outside the glossary still only matches itself in the same language, and spellings with hamza on alef in the stored text may be missed by the SQL prefilter (the in-memory score normalizes them). Open-vocabulary cross-language retrieval needs a multilingual embedding model through the Ollama provider; measuring that is a separate evaluation.

## Reranking

`RerankerProvider` is optional. Free/low-cost mode can use a no-op score-preserving reranker; paid/team configurations can attach a learned or hosted reranker without changing RAG orchestration.

## Context construction

Retrieved chunks are labeled `C1`, `C2`, etc. Context includes real document title, document ID, chunk ID and page number. The model is told to cite only those labels.

## Citation mapping

The model's output is not accepted as citation truth. Citation labels are parsed and resolved against the retrieval map. Unknown IDs are removed. Persisted `MessageCitation` records point to real chunk/document/page records and preserve source excerpts.

## Evaluation

`scripts/evaluate_rag.py` uses synthetic documents paired with expected pages. It measures:

- retrieval accuracy: expected source page appears in retrieved candidates (with the small synthetic corpus this is close to always true, so read it together with MRR and the citation rates);
- supported citation rate: the answer cites an expected page when support exists;
- cross-language citation rate: the same, restricted to questions and pages in different languages;
- citation accuracy: emitted citation IDs map to retrieved source IDs/pages;
- unsupported claim rate: generated answers with no valid supporting citation when support is expected.

The suite is deterministic and does not call paid APIs. Cases marked `held_out` were added together with the general glossary in place of a two-word list that only covered the original evaluation questions; with the previous list all six cited the wrong page. They guard the bridge against regressions, but they were written by the same people as the glossary, so they are not an independent measure of open-vocabulary quality.

`--report PATH` writes a `docmind-rag-evaluation-v1` JSON record: revision (with `-dirty` for uncommitted changes; on pull requests this is GitHub's merge commit, and `head_revision` is the branch commit), dataset path and SHA-256, provider configuration, metrics, thresholds and per-case top hit and cited pages. CI uploads it for 90 days. The browser job also keeps `portfolio-ocr.json`, `portfolio-extraction.json` and `portfolio-manifest.json`, which records the commit, CI run, provider configuration, Tesseract version and language packs from the worker container, and SHA-256 hashes of the uploaded fixtures.
