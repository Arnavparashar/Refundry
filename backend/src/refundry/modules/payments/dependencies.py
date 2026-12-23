from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from refundry.core.database import Transaction
from refundry.modules.payments.schemas import LinkedCaseLookup
from refundry.modules.payments.service import PaymentService


def _payment_service(request: Request, db: Transaction) -> PaymentService:
    lookup_for: Callable[[Session], LinkedCaseLookup] = request.app.state.linked_case_lookup
    return PaymentService(db, lookup_for(db))


Payments = Annotated[PaymentService, Depends(_payment_service)]
