"""Extract sentence claims and simple coordinated clauses."""

from __future__ import annotations

import re

from .evidence_matcher import informative, sentences


def extract_claims(answer: str) -> list[str]:
    """Split sentences, then split 'and' only when both sides carry content terms.

    This intentionally favors readable, conservative extraction over deep parsing.
    """
    claims: list[str] = []
    for sentence in sentences(answer):
        parts = re.split(r"\s+and\s+", sentence, flags=re.IGNORECASE)
        if len(parts) > 1 and all(informative(part) for part in parts):
            claims.extend(p.strip(" ,;") for p in parts if p.strip(" ,;"))
        else:
            claims.append(sentence)
    return claims
