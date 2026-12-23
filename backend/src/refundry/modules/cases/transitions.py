"""Every status change a case may make. A status missing here cannot be left."""

from collections.abc import Mapping

from refundry.core.errors import AppError, ErrorCode
from refundry.modules.cases.schemas import CaseStatus

_ALLOWED: Mapping[CaseStatus, frozenset[CaseStatus]] = {
    CaseStatus.NEW: frozenset({CaseStatus.INVESTIGATING}),
}
_CAN_LINK_PAYMENT = frozenset({CaseStatus.NEW, CaseStatus.INVESTIGATING})


def check_transition(current: CaseStatus, target: CaseStatus) -> None:
    if target in _ALLOWED.get(current, frozenset()):
        return
    if current is target:
        message = f"This case is already marked {_label(current)}."
    else:
        message = f"This case is marked {_label(current)}, so it cannot become {_label(target)}."
    raise AppError(ErrorCode.INVALID_TRANSITION, message)


def check_can_link_payment(current: CaseStatus) -> None:
    if current not in _CAN_LINK_PAYMENT:
        raise AppError(
            ErrorCode.INVALID_TRANSITION,
            f"This case is marked {_label(current)}, so its payment cannot be changed.",
        )


def _label(status: CaseStatus) -> str:
    return status.value.replace("_", " ").lower()
