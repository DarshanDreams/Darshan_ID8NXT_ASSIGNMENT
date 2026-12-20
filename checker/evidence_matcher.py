"""Small text matching helpers. These are signals, not semantic inference."""

from __future__ import annotations

import re
from dataclasses import dataclass

STOP_WORDS = frozenset("a an and are as at be been by can could for from had has have is it might of on or should that the their them then there these they this those to was were will would with you your we our".split())
NEGATIONS = frozenset({"not", "no", "never", "non", "cannot", "can't", "won't", "isn't", "aren't", "doesn't", "don't"})
QUALIFIERS = frozenset({"all", "every", "only", "always", "never", "must", "may", "some", "generally", "guaranteed", "required", "business", "calendar", "free", "unlimited"})


def normalize_phrases(text: str) -> str:
    """Normalize a few common policy phrases before token matching."""
    normalized = text.lower().replace("’", "'")
    normalized = re.sub(r"\bat the customer(?:'s)? expense\b", "the customer must pay", normalized)
    normalized = re.sub(r"\bat (?:the )?customer expense\b", "the customer must pay", normalized)
    normalized = re.sub(r"\bpostage\b", "shipping", normalized)
    return re.sub(r"\bcan\b", "may", normalized)


def tokens(text: str) -> list[str]:
    raw = [t.lower() for t in re.findall(r"[A-Za-z]+|\d+(?:\.\d+)?", normalize_phrases(text))]
    # A deliberately small plural normalizer improves matches like customer/customers.
    return [t[:-1] if len(t) > 3 and t.endswith("s") and not t.endswith("ss") and t not in QUALIFIERS and t not in NEGATIONS else t for t in raw]


def informative(text: str) -> set[str]:
    return {t for t in tokens(text) if t not in STOP_WORDS}


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|[\r\n]+", text.strip()) if s.strip()]


@dataclass(frozen=True)
class EvidenceMatch:
    snippet: str | None
    overlap: float
    shared: frozenset[str]


def best_evidence(claim: str, reference: str) -> EvidenceMatch:
    claim_terms = informative(claim)
    best = EvidenceMatch(None, 0.0, frozenset())
    for snippet in sentences(reference):
        shared = claim_terms & informative(snippet)
        score = len(shared) / len(claim_terms) if claim_terms else 0.0
        if score > best.overlap:
            best = EvidenceMatch(snippet, score, frozenset(shared))
    return best
