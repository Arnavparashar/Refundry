import datetime as dt
import json
from typing import Any

import pytest
from pydantic import ValidationError

from refundry.core.schemas import MAX_PAISE
from refundry.modules.intake_ai.interface import Complaint, ComplaintFacts, ReviewReason


def facts(**changes: Any) -> dict[str, Any]:
    return {
        "amount_paise": {"value": 125_000, "quote": "Rs 1,250"},
        "paid_on": {"value": dt.date(2026, 12, 21), "quote": "Monday"},
        "payee": {"value": "Simulated Stores", "quote": "Simulated Stores"},
        "payment_reference": {"value": "412345678901", "quote": "412345678901"},
        "review_reasons": frozenset(),
        **changes,
    }


NONE_FOUND = dict.fromkeys(("amount_paise", "paid_on", "payee", "payment_reference"))


def test_valid_facts_from_python_and_json() -> None:
    unclear = frozenset({ReviewReason.DATE_UNCLEAR})
    result = ComplaintFacts.model_validate(facts(review_reasons=unclear))
    assert result.needs_review
    assert ComplaintFacts.model_validate_json(result.model_dump_json()) == result
    assert not ComplaintFacts.model_validate(facts()).needs_review


def test_one_fact_may_be_missing_but_must_be_stated() -> None:
    assert ComplaintFacts.model_validate(facts(payee=None)).payee is None
    without_payee = facts()
    del without_payee["payee"]
    with pytest.raises(ValidationError):
        ComplaintFacts.model_validate(without_payee)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("amount_paise", 0),
        ("amount_paise", -1),
        ("amount_paise", 1250.0),
        ("amount_paise", "125000"),
        ("amount_paise", True),
        ("amount_paise", MAX_PAISE + 1),
        ("paid_on", "Monday"),
        ("paid_on", dt.datetime(2026, 12, 21, 9, 30)),
        ("payee", " "),
        ("payment_reference", "41234567890"),
        ("payment_reference", "4123456789012"),
        ("payment_reference", "412345678901\n"),
        ("payment_reference", "४१२३४५६७८९०१"),
        ("payment_reference", 412345678901),
    ],
)
def test_bad_values_are_rejected(field: str, value: object) -> None:
    with pytest.raises(ValidationError) as caught:
        ComplaintFacts.model_validate(facts(**{field: {"value": value, "quote": "as written"}}))
    assert caught.value.errors()[0]["loc"] == (field, "value")


@pytest.mark.parametrize("quote", ["", " \n", None])
def test_every_value_needs_a_quote(quote: str | None) -> None:
    with pytest.raises(ValidationError):
        ComplaintFacts.model_validate(facts(payee={"value": "Simulated Stores", "quote": quote}))
    with pytest.raises(ValidationError):
        ComplaintFacts.model_validate(facts(payee={"value": "Simulated Stores"}))


def test_quote_is_kept_exactly() -> None:
    result = ComplaintFacts.model_validate(facts(payee={"value": "Asha", "quote": " Asha  ko "}))
    assert result.payee is not None
    assert result.payee.quote == " Asha  ko "


def test_empty_result_must_say_nothing_was_found() -> None:
    nothing = frozenset({ReviewReason.NOTHING_FOUND})
    assert ComplaintFacts.model_validate(facts(**NONE_FOUND, review_reasons=nothing)).needs_review
    with pytest.raises(ValidationError):
        ComplaintFacts.model_validate(facts(**NONE_FOUND))
    with pytest.raises(ValidationError):
        ComplaintFacts.model_validate(facts(review_reasons=nothing))


@pytest.mark.parametrize("extra", ["payment_type", "amount_owed_paise", "deadline", "confidence"])
def test_other_fields_are_rejected(extra: str) -> None:
    with pytest.raises(ValidationError):
        ComplaintFacts.model_validate(facts(**{extra: None}))


def test_unknown_review_reason_is_rejected() -> None:
    body = json.dumps({**NONE_FOUND, "review_reasons": ["NOTHING_FOUND", "APPROVE"]})
    with pytest.raises(ValidationError):
        ComplaintFacts.model_validate_json(body)


def test_complaint_input() -> None:
    complaint = Complaint(text="Paisa kat gaya", received_on=dt.date(2026, 12, 23))
    with pytest.raises(ValidationError):
        complaint.text = "changed"  # type: ignore[misc]
    for text in ("", "  ", "a\x00b"):
        with pytest.raises(ValidationError):
            Complaint(text=text, received_on=dt.date(2026, 12, 23))
    with pytest.raises(ValidationError):
        Complaint(text="Paisa kat gaya", received_on=dt.datetime(2026, 12, 23, 9, 0))


def test_complaint_text_stays_out_of_repr_and_errors() -> None:
    complaint = Complaint(text="Paisa kat gaya", received_on=dt.date(2026, 12, 23))
    assert "Paisa" not in repr(complaint)
    assert "Simulated Stores" not in repr(ComplaintFacts.model_validate(facts()))
    with pytest.raises(ValidationError) as caught:
        ComplaintFacts.model_validate(facts(amount_paise={"value": "Paisa", "quote": "Paisa"}))
    assert "Paisa" not in str(caught.value)
