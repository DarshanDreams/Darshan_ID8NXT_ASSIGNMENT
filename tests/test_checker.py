import json
from pathlib import Path

from checker import Verdict, check_answer

REFERENCE = """Customers may return unopened items within 30 calendar days of purchase.
The customer pays return shipping. Refunds are issued to the original payment method.
Opened electronics cannot be returned. Support is available Monday through Friday."""


def verdicts(answer: str) -> list[Verdict]:
    return [result.verdict for result in check_answer(REFERENCE, answer)]


def test_four_verdict_categories():
    assert verdicts("Customers may return unopened items within 30 calendar days of purchase.") == [Verdict.SUPPORTED]
    assert verdicts("The moon is made of cheese.") == [Verdict.UNSUPPORTED]
    assert verdicts("Customers may return unopened items with free shipping.") == [Verdict.PARTIALLY_SUPPORTED]
    assert verdicts("Customers may return unopened items within 60 calendar days of purchase.") == [Verdict.CONTRADICTED]


def test_handwritten_example_cases():
    cases_path = Path(__file__).parents[1] / "examples" / "sample_cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    for case in cases:
        with_case = check_answer(REFERENCE, case["answer"])
        assert [result.verdict.value for result in with_case] == case["expected"], case["name"]


def test_negation_conflict():
    assert verdicts("Opened electronics can be returned.") == [Verdict.CONTRADICTED]


def test_multiple_claims_split():
    results = check_answer(REFERENCE, "Refunds are issued to the original payment method. The customer pays return shipping.")
    assert len(results) == 2
    assert all(r.verdict == Verdict.SUPPORTED for r in results)
    assert all(r.evidence for r in results)


def test_empty_inputs():
    assert check_answer("", "Some answer.") == []
    assert check_answer(REFERENCE, "   ") == []


def test_off_topic_has_no_fabricated_evidence():
    result = check_answer(REFERENCE, "The moon is made of cheese.")[0]
    assert result.evidence is None
    assert "No reference sentence" in result.explanation


def test_number_and_qualifier_mismatches():
    assert verdicts("Customers may return unopened items within 60 calendar days of purchase.")[0] == Verdict.CONTRADICTED
    for answer in ("Support is available Monday through Friday only.", "Support is always available Monday through Friday."):
        result = check_answer(REFERENCE, answer)[0]
        assert result.verdict == Verdict.PARTIALLY_SUPPORTED
        assert "qualifier" in result.explanation


def test_adversarial_evaluation_cases():
    cases_path = Path(__file__).parents[1] / "examples" / "adversarial_cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    for case in cases:
        actual = [result.verdict.value for result in check_answer(case["reference"], case["answer"])]
        assert actual == case["expected"], f"{case['name']}: expected {case['expected']}, got {actual}"
        assert case["actual"] == actual
        assert case["correct"] is True


def test_reported_qualifier_overclaim_is_not_supported():
    result = check_answer(
        "Refunds are generally processed within 5 days.",
        "Refunds are guaranteed within 5 days.",
    )[0]
    assert result.verdict == Verdict.PARTIALLY_SUPPORTED
    assert "qualifier" in result.explanation


def test_reported_unit_basis_mismatch_is_contradicted():
    result = check_answer(
        "Return shipping costs $8 per parcel.",
        "Return shipping costs $8 per item.",
    )[0]
    assert result.verdict == Verdict.CONTRADICTED
    assert "parcel" in result.explanation and "item" in result.explanation


def test_reported_policy_phrase_paraphrase_is_supported():
    result = check_answer(
        "The customer must pay for return postage.",
        "Return shipping is at the customer's expense.",
    )[0]
    assert result.verdict == Verdict.SUPPORTED


def test_qualifier_modality_and_scope_edges():
    assert check_answer("Customers may cancel an order.", "Customers must cancel an order.")[0].verdict == Verdict.PARTIALLY_SUPPORTED
    assert check_answer("Some customers may return items.", "All customers may return items.")[0].verdict == Verdict.PARTIALLY_SUPPORTED
    assert check_answer("Support is generally available.", "Support is guaranteed to be available.")[0].verdict == Verdict.PARTIALLY_SUPPORTED

def test_quantity_unit_mismatch_is_not_supported():
    result = check_answer("Returns are accepted within 30 days.", "Returns are accepted within 30 months.")[0]
    assert result.verdict == Verdict.CONTRADICTED


def test_streamlit_adapter_calls_existing_checker_and_summarizes():
    from app import evaluate_inputs, summarize

    results = evaluate_inputs(
        "Customers may return items within 30 days. Customers pay return shipping.",
        "Customers may return items within 30 days, and shipping is free.",
    )
    assert [item["verdict"] for item in results] == ["SUPPORTED", "PARTIALLY_SUPPORTED"]
    assert all(item["claim"] and item["explanation"] for item in results)
    assert summarize(results) == {
        "total": 2,
        "supported": 1,
        "partially_supported": 1,
        "unsupported": 0,
        "contradicted": 0,
    }


def test_streamlit_adapter_rejects_empty_inputs():
    from app import evaluate_inputs

    try:
        evaluate_inputs(" ", "An answer.")
    except ValueError as exc:
        assert "reference document" in str(exc)
    else:
        raise AssertionError("empty reference should be rejected")

    try:
        evaluate_inputs("A reference.", " ")
    except ValueError as exc:
        assert "AI-generated answer" in str(exc)
    else:
        raise AssertionError("empty answer should be rejected")
