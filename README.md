# Grounded or Not

A small Python project with both a CLI and a Streamlit web demo for checking answer claims against plain-text policy. The checker uses deterministic text matching and simple checks for numbers, negation, and qualifiers. It emits a verdict, a reference sentence when one matches, and a plain-language explanation for each claim.

## Architecture

- `checker/claim_extractor.py` splits sentences and simple claims joined by “and”.
- `checker/evidence_matcher.py` tokenizes text and chooses the reference sentence with the greatest informative-term overlap.
- `checker/grounding_checker.py` assigns one of four verdicts and produces evidence and explanation.
- `main.py` reads input files and prints readable results plus JSON (or JSON only with `--json`).
- `app.py` provides the Streamlit browser interface and calls the same checker function.
- `examples/` and `tests/` provide policy data, scenarios, and pytest coverage.

## Install and run

Requires Python 3.10 or later. The checker and CLI use only the standard library; the web interface uses Streamlit, and pytest runs the tests. Install the listed dependencies:

```sh
python -m pip install -r requirements.txt
```

Run against the included example files:

```sh
python main.py --reference examples/reference.txt --answer examples/answer.txt
```

The included files demonstrate the command. For your own reference and answer, use:

```sh
python main.py --reference policy.txt --answer answer.txt
```

Add `--json` to print structured JSON only. Each result includes `claim`, `verdict`, `evidence`, `explanation`, `matched_terms`, and `missing_terms`.

## Streamlit web demo

The root-level `app.py` provides a browser interface that calls the existing `checker.check_answer` function directly. It has reference and answer text areas, a sample loader, claim-by-claim evidence cards, verdict totals, and an expandable/downloadable JSON result. Text is processed in the active app session only; the project makes no external AI calls and does not write submitted text to persistent storage. If deployed on Streamlit Community Cloud, user text is sent to that hosted app runtime for processing.

Install the project dependencies from the repository root, then launch the app:

```sh
python -m pip install -r requirements.txt
streamlit run app.py
```

The CLI remains available with `python main.py --reference policy.txt --answer answer.txt`.

### Deploy on Streamlit Community Cloud

1. Publish this project to a public GitHub repository.
2. In Streamlit Community Cloud, create an app and select that repository and branch.
3. Set the app file path to `app.py`, then deploy.

`requirements.txt` is at the repository root for dependency installation. No secrets or external API configuration are needed.

## Example output

For `examples/reference.txt` and the answer “Customers may return unopened items within 60 calendar days of purchase.”:

```text
1. CONTRADICTED: Customers may return unopened items within 60 calendar days of purchase.
   Why: The claim gives number(s) ['60'], while the matching reference sentence gives ['30'].
   Evidence: Customers may return unopened items within 30 calendar days of purchase.
```

## Tests and scenarios

Run tests with:

```sh
python -m pytest -v
```

`examples/sample_cases.json` includes supported, unsupported, partially supported, contradicted-number, contradicted-negation, and off-topic examples. A test runs each of those authored cases against the included reference. Additional tests cover all verdicts, empty input, multiple claims, evidence, and number/qualifier behavior.

## Adversarial review

`examples/adversarial_cases.json` records 18 additional cases with the reference, answer, expected verdicts, actual verdicts from this run, and a `correct` flag. The complete set passed: **18/18 expected verdicts matched**. Coverage includes the requested compound return/refund example, paraphrase, number and date mismatches, negation (including “non-refundable”), missing and universal qualifiers, conflicting reference statements, off-topic claims, and similar vocabulary with a different action. Pytest reruns these examples rather than trusting the recorded outcomes.

The three follow-up regression probes now return: `PARTIALLY_SUPPORTED` for “generally” versus “guaranteed”; `CONTRADICTED` for `$8 per parcel` versus `$8 per item`; and `SUPPORTED` for “must pay for return postage” versus “at the customer's expense.” Additional tests cover may/must modality, all/some scope, and days/months units.

The implementation adds a short qualifier set, explicit unit/basis extraction, and a small phrase normalizer for `postage`/`shipping` and customer-expense wording. `can` is normalized to `may` for common ability/permission paraphrases. These are deliberately visible rules rather than a general semantic model.

The review exposed and fixed three false-positive paths: tokenization missed “non-” negation, a claim could be called supported even when another relevant policy sentence contradicted it, and shared subject words could outweigh a different action. The checker now flags these cases as contradicted, partially supported due to ambiguity, or unsupported. It also checks explicit month/day/year date mismatches.

## Limits and next steps

This is an explainable baseline, not a semantic entailment model. Token overlap can miss paraphrases and can mistake shared vocabulary for support. Simple sentence splitting and “and” splitting do not perform full linguistic claim extraction. Negation and qualifier checks are heuristic and may flag unrelated differences. Action checks use a small hand-written verb list and can miss less common actions. Unit detection covers a limited set of common units and `per X` bases; it may not understand conversions or implicit units. Phrase normalization handles only the listed common expressions and can collapse distinctions in other contexts. Qualifier comparisons detect presence differences but do not fully model scope or logical interactions. Date parsing supports explicit month/day/year forms only. Number comparison is literal, so equivalent formats or units may be treated as conflicts. Evidence is one best matching reference sentence; a claim needing multiple sentences may be under-supported. The checker does not implement omitted-fact detection.

With more time, I would build a more deliberate claim-to-evidence matcher and evaluate its decisions against a small human-labeled set, especially paraphrases and multi-sentence evidence.

