from typing import Any
from uuid import uuid4

import pytest
from pydantic import ValidationError

from refundry.modules.audit.schemas import CaseEventList, PaymentLinkedEvent
from refundry.modules.auth.schemas import LoginRequest
from refundry.modules.cases.schemas import CaseCreate, CaseListQuery


def test_case_create_trims_and_treats_blank_reference_as_none() -> None:
    case = CaseCreate(
        customer_name="  Asha Rao ", complaint=" Money left my account ", payment_reference="  "
    )
    assert case.customer_name == "Asha Rao"
    assert case.complaint == "Money left my account"
    assert case.payment_reference is None
    assert CaseListQuery(q=" ").q is None


def test_password_is_kept_exactly_and_out_of_repr() -> None:
    login = LoginRequest(username=" asha ", password=" pass word ")
    assert (login.username, login.password) == ("asha", " pass word ")
    assert "pass word" not in repr(login)


def event(**changes: Any) -> dict[str, Any]:
    return {
        "id": uuid4(),
        "kind": "PAYMENT_LINKED",
        "actor": {"id": uuid4(), "display_name": "Asha Rao"},
        "details": {"payment_reference": "412345678901", "previous_payment_reference": None},
        "occurred_at": "2026-12-21T00:30:00+05:30",
        "request_id": "r1",
        **changes,
    }


def test_event_details_follow_kind_and_times_are_utc() -> None:
    [linked] = CaseEventList.model_validate({"items": [event()]}).items
    assert isinstance(linked, PaymentLinkedEvent)
    assert linked.model_dump(mode="json")["occurred_at"] == "2026-12-20T19:00:00Z"
    with pytest.raises(ValidationError):
        CaseEventList.model_validate({"items": [event(kind="CASE_CREATED")]})
    with pytest.raises(ValidationError):
        CaseEventList.model_validate({"items": [event(occurred_at="2026-12-21T00:30:00")]})
