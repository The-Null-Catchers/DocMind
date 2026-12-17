"""Deterministic Arabic/English term normalization for keyword retrieval.

The default CI and demo stack uses feature-hash embeddings, which have no notion of
meaning across languages. Keyword scoring therefore needs its own bridge between an
English question and an Arabic page (and the reverse). This module provides it in
three steps:

1. Normalize spelling: case-fold, drop Arabic diacritics and tatweel, and unify
   alef, yaa and taa marbuta variants.
2. Reduce surface forms: strip common Arabic proclitics (wa-, fa-, bi-, li-, ka-, the
   article al- and lil-) and light English inflections, keeping a minimum stem length.
3. Map both languages onto a shared concept through a general document glossary.

This is a lexical bridge, not semantic understanding. A term that is outside the
glossary still only matches the same word in the same language. Deployments that
need open-vocabulary cross-language retrieval should use a multilingual embedding
model (see docs/local-ai.md).
"""

from __future__ import annotations

import re
from functools import lru_cache

from .bilingual_glossary import GLOSSARY

_ARABIC_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_ARABIC_LETTER_MAP = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})
# Longest first, so that wa- followed by al- is stripped as one prefix rather than wa- alone.
_ARABIC_PREFIXES = ("وبال", "وال", "بال", "كال", "فال", "لل", "ال", "و", "ف", "ب", "ل", "ك")
_ARABIC_MIN_STEM = 3
_ARABIC = re.compile(r"[؀-ۿ]")

STOPWORDS = frozenset(
    {
        # English question and function words.
        "a", "an", "and", "are", "as", "at", "be", "by", "can", "did", "do", "does", "for",
        "from", "has", "have", "how", "in", "into", "is", "it", "its", "much", "of", "on",
        "or", "the", "their", "there", "this", "to", "was", "were", "what", "when", "where",
        "which", "who", "whom", "why", "will", "with",
        # Arabic question and function words, already normalized.
        "ما", "ماذا", "متي", "من", "اين", "كيف", "كم", "هل", "هي", "هو", "في", "الي", "علي",
        "عن", "مع", "ان", "او", "ثم", "هذا", "هذه", "ذلك", "تلك", "التي", "الذي",
    }
)


def normalize(token: str) -> str:
    token = token.casefold()
    if _ARABIC.search(token):
        token = _ARABIC_DIACRITICS.sub("", token).translate(_ARABIC_LETTER_MAP)
    return token


def _arabic_stem(token: str) -> str:
    for prefix in _ARABIC_PREFIXES:
        if token.startswith(prefix) and len(token) - len(prefix) >= _ARABIC_MIN_STEM:
            return token[len(prefix):]
    return token


def _english_stem(token: str) -> str:
    for suffix, replacement in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if token.endswith(suffix) and len(token) - len(suffix) >= 3 and not token.endswith("ss"):
            return token[: len(token) - len(suffix)] + replacement
    return token


def stem(token: str) -> str:
    token = normalize(token)
    return _arabic_stem(token) if _ARABIC.search(token) else _english_stem(token)


@lru_cache(maxsize=1)
def _concepts() -> dict[str, str]:
    index: dict[str, str] = {}
    for forms in GLOSSARY:
        concept = stem(forms[0])
        for form in forms:
            index.setdefault(stem(form), concept)
            index.setdefault(normalize(form), concept)
    return index


def canonical(token: str) -> str:
    """Return the shared concept for a token, or its stem when it is not in the glossary."""
    concepts = _concepts()
    normalized = normalize(token)
    if normalized in concepts:
        return concepts[normalized]
    stemmed = stem(normalized)
    return concepts.get(stemmed, stemmed)


def tokens(value: str) -> list[str]:
    return re.findall(r"\w+", value.casefold())


def content_terms(value: str) -> list[str]:
    raw = tokens(value)
    kept = [term for term in raw if normalize(term) not in STOPWORDS]
    return kept or raw


def concept_set(value: str, *, drop_stopwords: bool) -> set[str]:
    terms = content_terms(value) if drop_stopwords else tokens(value)
    return {canonical(term) for term in terms}


@lru_cache(maxsize=1)
def _forms_by_concept() -> dict[str, tuple[str, ...]]:
    grouped: dict[str, list[str]] = {}
    for forms in GLOSSARY:
        concept = canonical(forms[0])
        grouped.setdefault(concept, []).extend(form.casefold() for form in forms)
    return {concept: tuple(dict.fromkeys(forms)) for concept, forms in grouped.items()}


def surface_forms(term: str) -> tuple[str, ...]:
    """Spellings to look for in raw text: the term, its stem and its glossary forms."""
    term = term.casefold()
    return tuple(dict.fromkeys((term, stem(term), *_forms_by_concept().get(canonical(term), ()))))
