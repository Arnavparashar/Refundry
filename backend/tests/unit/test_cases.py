from itertools import product

import pytest

from refundry.core.errors import AppError, ErrorCode
from refundry.modules.cases.schemas import CaseStatus
from refundry.modules.cases.transitions import check_can_link_payment, check_transition
from refundry.modules.payments.service import mask_upi_id


def test_only_one_status_change_is_allowed() -> None:
    allowed = []
    for current, target in product(CaseStatus, CaseStatus):
        try:
            check_transition(current, target)
        except AppError as error:
            assert error.code is ErrorCode.INVALID_TRANSITION
        else:
            allowed.append((current, target))
    assert allowed == [(CaseStatus.NEW, CaseStatus.INVESTIGATING)]


def test_payment_can_change_only_while_the_case_is_open() -> None:
    check_can_link_payment(CaseStatus.NEW)
    check_can_link_payment(CaseStatus.INVESTIGATING)
    with pytest.raises(AppError, match="awaiting approval"):
        check_can_link_payment(CaseStatus.AWAITING_APPROVAL)


@pytest.mark.parametrize(
    ("upi_id", "masked"),
    [
        ("rahul@simbank", "ra***@simbank"),
        ("9800000000@simbank", "98***@simbank"),
        ("abc@simbank", "ab***@simbank"),
        ("ab@simbank", "a***@simbank"),
        ("a@simbank", "***@simbank"),
    ],
)
def test_masking_never_shows_the_whole_name(upi_id: str, masked: str) -> None:
    assert mask_upi_id(upi_id) == masked
