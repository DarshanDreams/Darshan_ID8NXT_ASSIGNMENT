"""Verdict logic for answer claims."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from enum import Enum

from .claim_extractor import extract_claims
from .evidence_matcher import NEGATIONS, QUALIFIERS, best_evidence, informative, sentences, tokens


class Verdict(str, Enum):
    SUPPORTED = "SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    CONTRADICTED = "CONTRADICTED"


@dataclass(frozen=True)
class ClaimResult:
    claim: str
    verdict: Verdict
    evidence: str | None
    explanation: str
    matched_terms: list[str]
    missing_terms: list[str]

    def to_dict(self) -> dict[str, object]:
        result = asdict(self)
        result["verdict"] = self.verdict.value
        return result


def _numbers(text: str) -> set[str]:
    return set(re.findall(r"\b\d+(?:\.\d+)?\b", text))


def _units(text: str) -> set[str]:
    """Return explicit quantity units and per-item bases for conservative comparison."""
    normalized = text.lower()
    units = set()
    for match in re.findall(r"\bper\s+(?:each\s+)?([a-z]+)\b", normalized):
        units.add(match[:-1] if match.endswith("s") else match)
    for match in re.findall(r"\b\d+(?:\.\d+)?\s*(days?|weeks?|months?|years?|hours?|minutes?|items?|parcels?|orders?)\b", normalized):
        units.add(match[:-1] if match.endswith("s") else match)
    return units


def _dates(text: str) -> set[str]:
    months = "january|february|march|april|may|june|july|august|september|october|november|december"
    pattern = rf"\b(?:{months})\s+\d{{1,2}}(?:st|nd|rd|th)?[,]?\s+\d{{4}}\b"
    return {re.sub(r"[,\s]+", " ", value.lower()).strip() for value in re.findall(pattern, text, flags=re.IGNORECASE)}


def _polarity(text: str) -> bool:
    return any(t in NEGATIONS for t in tokens(text))


ACTION_TERMS = frozenset({"return", "exchange", "refund", "cancel", "replace", "approve", "deny", "ship", "deliver", "charge", "pay"})


def _same_subject_overlap(claim: str, evidence: str) -> bool:
    ct, et = informative(claim), informative(evidence)
    return bool(ct & et) and len(ct & et) / max(1, min(len(ct), len(et))) >= 0.5


def evaluate_claim(claim: str, reference: str) -> ClaimResult:
    match = best_evidence(claim, reference)
    evidence = match.snippet
    claim_terms = informative(claim)
    shared = set(match.shared)
    missing = sorted(claim_terms - shared)
    if evidence is None or not shared:
        return ClaimResult(claim, Verdict.UNSUPPORTED, None, "No reference sentence shares informative terms with this claim; no evidence was found.", [], sorted(claim_terms))

    ref_numbers, claim_numbers = _numbers(evidence), _numbers(claim)
    if ref_numbers and claim_numbers and ref_numbers != claim_numbers and _same_subject_overlap(claim, evidence):
        return ClaimResult(claim, Verdict.CONTRADICTED, evidence, f"The claim gives number(s) {sorted(claim_numbers)}, while the matching reference sentence gives {sorted(ref_numbers)}.", sorted(shared), missing)

    ref_units, claim_units = _units(evidence), _units(claim)
    if ref_units and claim_units and ref_units != claim_units and _same_subject_overlap(claim, evidence):
        return ClaimResult(claim, Verdict.CONTRADICTED, evidence, f"The reference uses unit/basis {sorted(ref_units)}, while the claim uses {sorted(claim_units)}.", sorted(shared), missing)

    ref_dates, claim_dates = _dates(evidence), _dates(claim)
    if ref_dates and claim_dates and ref_dates != claim_dates and _same_subject_overlap(claim, evidence):
        return ClaimResult(claim, Verdict.CONTRADICTED, evidence, f"The claim gives date(s) {sorted(claim_dates)}, while the matching reference sentence gives {sorted(ref_dates)}.", sorted(shared), missing)

    ref_neg, claim_neg = _polarity(evidence), _polarity(claim)
    if ref_neg != claim_neg and _same_subject_overlap(claim, evidence):
        return ClaimResult(claim, Verdict.CONTRADICTED, evidence, "The claim and matching reference sentence have opposite negation polarity.", sorted(shared), missing)

    for other in sentences(reference):
        if other == evidence or not _same_subject_overlap(claim, other):
            continue
        other_numbers = _numbers(other)
        if (ref_numbers and other_numbers and ref_numbers != other_numbers) or _polarity(other) != ref_neg:
            return ClaimResult(claim, Verdict.PARTIALLY_SUPPORTED, evidence, "The reference contains another similarly relevant sentence that conflicts with this evidence, so support is ambiguous.", sorted(shared), missing)

    claim_actions = set(tokens(claim)) & ACTION_TERMS
    evidence_actions = set(tokens(evidence)) & ACTION_TERMS
    if claim_actions and evidence_actions and claim_actions.isdisjoint(evidence_actions) and _same_subject_overlap(claim, evidence):
        return ClaimResult(claim, Verdict.UNSUPPORTED, evidence, "The claim uses an action that differs from the action stated in the closest reference sentence.", sorted(shared), missing)

    ct, et = set(tokens(claim)), set(tokens(evidence))
    qualifier_mismatch = (ct & QUALIFIERS) ^ (et & QUALIFIERS)
    if qualifier_mismatch and match.overlap >= 0.35:
        return ClaimResult(claim, Verdict.PARTIALLY_SUPPORTED, evidence, "The main topic matches, but an important qualifier (such as may, must, generally, guaranteed, only, always, or never) differs or is absent.", sorted(shared), missing)

    if match.overlap >= 0.8:
        explanation = f"{len(shared)} of {len(claim_terms)} informative claim terms appear in the best matching reference sentence, with no detected number or negation conflict."
        verdict = Verdict.SUPPORTED
    elif match.overlap >= 0.35:
        explanation = f"The reference supports some claim terms ({len(shared)} of {len(claim_terms)}), but other informative details are absent."
        verdict = Verdict.PARTIALLY_SUPPORTED
    else:
        explanation = "The reference has limited topical overlap but does not provide enough matching detail to support the claim."
        verdict = Verdict.UNSUPPORTED
    return ClaimResult(claim, verdict, evidence, explanation, sorted(shared), missing)


def check_answer(reference: str, answer: str) -> list[ClaimResult]:
    """Extract and evaluate each claim in an answer."""
    if not reference.strip() or not answer.strip():
        return []
    return [evaluate_claim(claim, reference) for claim in extract_claims(answer)]
