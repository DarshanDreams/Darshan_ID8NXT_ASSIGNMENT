# Grounded or Not

Grounded or Not is a deterministic prototype for checking whether claims in an AI-generated customer-support answer are supported by a policy document. It identifies claims, compares them with reference sentences, and reports a verdict with the closest evidence and an explanation.

The checker makes no external AI or paid API calls. It is intended as a transparent first-pass review aid, not as a substitute for human policy review.

## Assessment approach

Each extracted claim receives one of four verdicts:

- **SUPPORTED** — strong term overlap with no detected conflict.
- **PARTIALLY_SUPPORTED** — some details match, but important details are missing or qualifiers differ.
- **UNSUPPORTED** — the reference provides too little relevant evidence.
- **CONTRADICTED** — a detected conflict exists, such as a different number, unit, date, or negation.

The implementation combines informative-term overlap with explicit checks for numbers, common units, dates, negation, selected actions, and qualifiers. Results include the claim, verdict, best-matching reference sentence, explanation, and matched or missing terms.

## Example

Given the policy:

> Customers may return unopened items within 30 calendar days of purchase.

The claim “Customers may return unopened items within 60 calendar days of purchase” is reported as **CONTRADICTED**, with the policy sentence shown as evidence and the number mismatch explained.

## Run and validate

Requires Python 3.10 or later. The command-line checker uses the Python standard library. The dependency list also includes pytest and Streamlit for the test suite and browser interface.

```sh
python -m pip install -r requirements.txt
python main.py --reference examples/reference.txt --answer examples/answer.txt
python -m pytest -q
```

The CLI accepts reference and answer text files and can emit JSON with `--json`. The Streamlit interface in `app.py` calls the same checker function.

The authored examples cover supported, unsupported, partially supported, contradicted, and off-topic claims. The test suite also exercises multiple claims, empty inputs, evidence selection, qualifier and unit mismatches, and adversarial examples.

## Verification

- Pytest suite: **16 passed**.
- Adversarial scenarios: **18/18 expected verdicts matched**.
- CLI example: executed successfully; the 60-day claim was identified as contradicted by the 30-day policy.
- Streamlit: launched locally; the health endpoint returned **HTTP 200**.

## Implementation

- `checker/claim_extractor.py` splits answer text into sentence-level claims and simple clauses.
- `checker/evidence_matcher.py` tokenizes text and selects the reference sentence with the greatest informative-term overlap.
- `checker/grounding_checker.py` applies the matching signals and produces structured verdicts.
- `main.py` provides the command-line interface; `app.py` provides the Streamlit interface.
- `examples/` contains the reference policy and authored scenarios; `tests/` contains pytest coverage.

## Limitations and next step

This is a heuristic baseline, not a semantic entailment system. Term overlap can miss paraphrases or mistake shared vocabulary for support. Sentence and clause splitting is intentionally simple; evidence that spans multiple reference sentences may be missed. Negation, qualifier, unit, date, and action checks cover selected patterns and may misclassify more complex wording. Number comparison is literal, and the checker does not identify required facts omitted from an answer.

The next improvement would be to evaluate against a human-labeled set of policy-answer pairs, then refine claim-to-evidence matching for paraphrases and multi-sentence evidence.
