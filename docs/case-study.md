# DocMind: engineering case study

## Problem and user

A student or analyst has a mix of English and Arabic documents, some of them scanned, and wants answers they can check: every claim should point to a real page, and a question the documents cannot answer should get "I couldn't find support", not a confident guess. DocMind ingests the documents (with OCR for scans), indexes them per workspace, answers questions with page citations, and extracts tables and structured fields. The saved result is a conversation whose citations open the cited page.

## Decision 1: the server, not the model, decides what counts as a citation

Retrieved chunks are given to the model labeled `C1`, `C2` and so on, with their real document and page. When the answer comes back, DocMind parses the labels and resolves each against the retrieval map it built; labels that were never retrieved are stripped from the answer, and only resolved citations are stored, pointing at real chunk, document and page rows (`app/services/citations.py`). Retrieval itself filters by workspace before ranking.

**Alternative considered:** let the model write citations freely (for example page numbers or quoted titles) and display them. That is simpler and works with any model, but a model can invent a page or cite a document from someone else's workspace, and the UI would present it as evidence. Server-side resolution limits what a weak or misbehaving model can claim, at the cost of a stricter prompt format and answers that lose a citation when the model uses a label incorrectly.

## Decision 2: deterministic providers by default, behind replaceable interfaces

`LLMProvider`, `EmbeddingProvider`, `OCRProvider` and `RerankerProvider` are interfaces. The default configuration, used in CI and the demo, is a 384-dimension feature-hash embedding and a mock grounded generator, with Tesseract for OCR; Ollama and hosted providers plug in through configuration. Every evaluation report records which providers produced it.

**Alternative considered:** evaluate with a hosted LLM and a multilingual embedding model from the start. That would give better open-vocabulary answers, but CI would need paid keys, results would drift as the model changes, and a regression in DocMind's own retrieval code could hide behind a stronger model. The cost of deterministic providers is that they show how DocMind's pipeline behaves, not how good a real model is, and they exposed the failure below.

## An actual failure: English questions cited the wrong Arabic page

Hash embeddings carry no meaning across languages, so an English question about an Arabic document can only be matched by the keyword side of hybrid retrieval. The evaluation (`scripts/evaluate_rag.py`, a gate in every CI run) caught this: an English question about the budget in the Arabic Atlas document cited the wrong page. The first fix was a two-word English–Arabic list that happened to cover the evaluation's questions. When six new held-out cross-language cases were written, all six cited the wrong page with that list: the fix had been fitted to the test.

The replacement, merged in #44, is a general lexical bridge (`app/services/lexicon.py` and `app/services/bilingual_glossary.py`): Arabic spelling normalization, removal of common Arabic prefixes and light English inflections, and a glossary that maps English and Arabic forms of general document vocabulary (money, agreements, dates, organizations, places, activities) to shared concepts. With it, all 16 evaluation cases pass, including the six held-out ones, and the cross-language citation rate is 1.0 ([report](../evidence/rag-evaluation.json), with dataset hash and providers).

When support does not exist the system must say so. The browser suite asks "What is the lunar banana compliance threshold?" in a populated workspace and a budget question in an empty one; both answers are "I couldn't find support for that in the selected documents." with zero citations, and starting a conversation in one workspace over another workspace's document is rejected.

Limits: the bridge is lexical. A word outside the glossary still only matches itself, and the held-out cases were written by the same people as the glossary, so they guard against regressions rather than measure open-vocabulary quality. Real cross-language retrieval needs a multilingual embedding model through Ollama, which has not been evaluated yet ([RAG](rag.md)).
