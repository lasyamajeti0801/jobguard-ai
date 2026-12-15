"""Named Entity Recognition (ORG, MONEY, GPE, PERSON) with spaCy + deterministic fallback."""

from __future__ import annotations

from functools import lru_cache
import re
from typing import Any

MONEY_RE = re.compile(
    r"(?:[$€£₹]\s?\d[\d,]*(?:\.\d+)?(?:\s?[kKmM])?|\b(?:USD|EUR|GBP|INR|CAD|AUD)\s?\d[\d,]*(?:\.\d+)?)",
    re.IGNORECASE,
)
ORG_RE = re.compile(
    r"\b([A-Z][A-Za-z0-9&'-]+(?:\s+[A-Z][A-Za-z0-9&'-]+){0,3}\s+"
    r"(?:Inc\.?|LLC|Ltd\.?|Corp\.?|Corporation|Labs|Systems|Technologies|Solutions|Group))\b"
)
GPE_RE = re.compile(
    r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?,\s*(?:[A-Z]{2}|USA|UK|India|Canada|Germany|Remote))\b"
)
PERSON_RE = re.compile(
    r"\b(?:Mr\.|Ms\.|Mrs\.|Dr\.|HR\s+Manager|Recruiter)\s+([A-Z][a-z]+\s+[A-Z][a-z]+)\b"
)


@lru_cache(maxsize=1)
def _load_spacy_nlp():
    try:
        import spacy

        return spacy.load("en_core_web_sm")
    except Exception:
        return None


def extract_entities(text: str | None) -> dict[str, Any]:
    """Extract ORG, MONEY, GPE, and PERSON entities plus counts and missing_org flag."""
    raw = (text or "").strip()
    entities: dict[str, set[str]] = {"ORG": set(), "MONEY": set(), "GPE": set(), "PERSON": set()}

    if not raw:
        return {
            "entities": {k: [] for k in entities},
            "counts": {k: 0 for k in entities},
            "missing_org": True,
        }

    nlp = _load_spacy_nlp()
    if nlp is not None:
        doc = nlp(raw[:20000])
        for ent in doc.ents:
            if ent.label_ in entities:
                entities[ent.label_].add(ent.text.strip())

    # Augment/fallback deterministically
    for m in MONEY_RE.findall(raw):
        entities["MONEY"].add(m.strip())
    for m in ORG_RE.findall(raw):
        entities["ORG"].add(m.strip())
    for m in GPE_RE.findall(raw):
        entities["GPE"].add(m.strip())
    for m in PERSON_RE.findall(raw):
        entities["PERSON"].add(m.strip())

    sorted_entities = {k: sorted(v) for k, v in entities.items()}
    counts = {k: len(v) for k, v in sorted_entities.items()}
    return {
        "entities": sorted_entities,
        "counts": counts,
        "missing_org": counts["ORG"] == 0,
    }
