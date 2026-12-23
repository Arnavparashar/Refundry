"""Simulated people, payments and cases. Everything here is invented.

Times are written in India time, in December 2026, and can be moved forward by whole weeks so that a
demo stays recent. References keep their digits. IDs are derived from a name, so a second run
finds every row already there and leaves it alone.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid5

from sqlalchemy.orm import Session

from refundry.core.clock import INDIA
from refundry.core.config import DemoSettings
from refundry.core.database import Base
from refundry.modules.audit import service as audit
from refundry.modules.audit.schemas import (
    CaseCreatedDetails,
    InvestigationStartedDetails,
    PaymentLinkedDetails,
)
from refundry.modules.auth.models import User
from refundry.modules.auth.schemas import Role
from refundry.modules.auth.service import hash_password
from refundry.modules.cases import repository as cases
from refundry.modules.cases.models import Case
from refundry.modules.cases.schemas import CaseStatus
from refundry.modules.payments.models import Payment, PaymentEventRow
from refundry.modules.payments.schemas import EventOutcome, PaymentEventKind, PaymentType

_IDS = UUID("5f0c8a52-6f0e-4b7e-9d3c-2f1a7c9e4b10")
_REQUEST_ID = "seed"

_USERS = [
    ("asha", "Asha Rao", Role.STAFF),
    ("meera", "Meera Nair", Role.STAFF),
    ("vikram", "Vikram Sethi", Role.APPROVER),
]


@dataclass(frozen=True)
class _Payment:
    reference: str
    type: PaymentType
    rupees: str
    payer: tuple[str, str]
    payee: tuple[str, str]
    paid_at: str
    reversed_at: str | None = None
    credited: bool = False
    reversal_failed_at: str | None = None


@dataclass(frozen=True)
class _Case:
    customer: str
    complaint: str
    opened_at: str
    opened_by: str
    reported: str | None = None
    # Linked by hand after opening. A matching reported reference is linked when the case opens.
    linked: tuple[str, str] | None = None
    started: tuple[str, str] | None = None


_P, _M = PaymentType.PERSON, PaymentType.MERCHANT

# "Namuna", "Kalpanik" and "Udaharan" mean sample, imaginary and example.
_ROHAN = ("Rohan Namuna", "rohan.namuna")
_KAVITA = ("Kavita Kalpanik", "kavita.k")
_IMRAN = ("Imran Udaharan", "imran.u")
_SUNITA = ("Sunita Namuna", "sunita.n")
_DEEPAK = ("Deepak Kalpanik", "deepak.k")
_FATIMA = ("Fatima Udaharan", "fatima.u")
_ARJUN = ("Arjun Namuna", "arjun.namuna")
_PRIYA = ("Priya Kalpanik", "priya.k")
_GURPREET = ("Gurpreet Udaharan", "gurpreet.u")
_LAKSHMI = ("Lakshmi Namuna", "lakshmi.n")
_SHOP = ("Example Kirana Store", "example.kirana")
_TEA = ("Sample Tea Stall", "sample.tea")
_RECHARGE = ("Imaginary Mobile Recharge", "imaginary.recharge")
_MEDICINE = ("Pretend Medical Store", "pretend.medical")
_BOOKS = ("Make-Believe Books", "makebelieve.books")
_TRAVEL = ("Nowhere Bus Tickets", "nowhere.bus")

_PAYMENTS = [
    _Payment("635512340001", _M, "2400.00", _ROHAN, _SHOP, "2026-12-21 11:20"),
    # Just after midnight in India, so still 20 December in UTC.
    _Payment("635512340002", _P, "5000.00", _KAVITA, _IMRAN, "2026-12-21 00:30"),
    # Same amount, same day, same people: only the reference tells them apart.
    _Payment("635312340003", _M, "999.00", _SUNITA, _RECHARGE, "2026-12-19 10:05"),
    _Payment(
        "635312340004", _M, "999.00", _SUNITA, _RECHARGE, "2026-12-19 10:09", "2026-12-19 10:40"
    ),
    # Reversed within the time allowed.
    _Payment("634912340005", _P, "1200.00", _DEEPAK, _FATIMA, "2026-12-15 18:30",
             "2026-12-16 09:15"),
    _Payment("634512340006", _M, "349.50", _ARJUN, _TEA, "2026-12-11 08:45", "2026-12-14 13:00"),
    _Payment("634412340007", _M, "1875.00", _PRIYA, _MEDICINE, "2026-12-10 20:10",
             "2026-12-15 23:30"),
    # Reversed late.
    _Payment("634212340008", _P, "15000.00", _GURPREET, _LAKSHMI, "2026-12-08 12:00",
             "2026-12-12 16:20"),
    _Payment("633912340009", _M, "4250.00", _IMRAN, _BOOKS, "2026-12-05 17:40", "2026-12-14 10:10"),
    _Payment("634812340010", _P, "750.00", _FATIMA, _ARJUN, "2026-12-14 21:15", "2026-12-18 11:00"),
    # Never reversed.
    _Payment("634612340011", _P, "125000.00", _LAKSHMI, _GURPREET, "2026-12-12 14:25"),
    _Payment("634712340012", _M, "620.00", _DEEPAK, _TRAVEL, "2026-12-13 06:50"),
    _Payment("635012340013", _P, "3300.00", _ROHAN, _PRIYA, "2026-12-16 19:05"),
    _Payment("635112340014", _M, "89.00", _KAVITA, _TEA, "2026-12-17 16:35"),
    _Payment("635212340015", _P, "10000.00", _ARJUN, _SUNITA, "2026-12-18 22:50"),
    _Payment("635212340016", _M, "2150.75", _FATIMA, _MEDICINE, "2026-12-18 09:25"),
    _Payment("635412340017", _P, "450.00", _PRIYA, _DEEPAK, "2026-12-20 13:10"),
    _Payment("635412340018", _M, "7999.00", _GURPREET, _BOOKS, "2026-12-20 18:55"),
    _Payment("634312340019", _M, "560.00", _LAKSHMI, _SHOP, "2026-12-09 11:11",
             reversal_failed_at="2026-12-13 04:00"),
    _Payment("635512340020", _P, "2000.00", _IMRAN, _ROHAN, "2026-12-21 23:45"),
    # These have no case.
    _Payment("635012340021", _M, "315.00", _SUNITA, _SHOP, "2026-12-16 10:30", credited=True),
    _Payment("635312340022", _P, "2500.00", _DEEPAK, _KAVITA, "2026-12-19 15:00", credited=True),
    _Payment("635512340023", _M, "1499.00", _PRIYA, _TRAVEL, "2026-12-21 07:30"),
    _Payment("635612340024", _P, "600.00", _ARJUN, _LAKSHMI, "2026-12-22 09:40",
             "2026-12-22 10:05"),
    _Payment("635612340025", _M, "2400.00", _FATIMA, _SHOP, "2026-12-22 11:50"),
]  # fmt: skip

_CASES = [
    _Case("Imran Udaharan", "The bookshop never got my ₹4,250 and the refund took nine days.",
          "2026-12-14 11:30", "meera", "633912340009", started=("asha", "2026-12-14 15:10")),
    _Case("Lakshmi Namuna", "मैंने दुकान पर 560 रुपये दिए थे, पैसे कट गए पर दुकानदार को नहीं मिले।",
          "2026-12-14 12:45", "asha", "634312340019", started=("asha", "2026-12-14 12:50")),
    _Case("Lakshmi Namuna", "₹1,25,000 left my account for Gurpreet and nothing reached them.",
          "2026-12-14 16:20", "asha", "634612340011", started=("meera", "2026-12-14 16:45")),
    _Case("Gurpreet Udaharan", "Lakshmi ko 15000 bheje the, paise wapas aaye par chaar din baad.",
          "2026-12-15 10:05", "meera", "634212340008", started=("meera", "2026-12-15 10:30")),
    _Case("Deepak Kalpanik", "Bus ticket ke 620 rupaye kat gaye, ticket nahi mila.",
          "2026-12-15 11:15", "asha", linked=("634712340012", "2026-12-15 12:05"),
          started=("asha", "2026-12-15 11:40")),
    _Case("Priya Kalpanik", "Medical store said my payment of ₹1,875 failed but I was charged.",
          "2026-12-15 14:00", "meera", "634412340007"),
    _Case("Arjun Namuna", "चाय वाले को 349.50 रुपये भेजे थे, पैसे तीन दिन बाद वापस आए।",
          "2026-12-15 17:25", "asha", "634512340006"),
    _Case("Deepak Kalpanik", "Sent 1200 to Fatima last night, she says it has not come.",
          "2026-12-16 08:50", "meera", "634912340005", started=("asha", "2026-12-16 09:30")),
    _Case("Naveen Udaharan", "Paisa kat gaya lekin saamne wale ko mila nahi, please check karo.",
          "2026-12-16 13:35", "asha", "600000000001"),
    _Case("Fatima Udaharan", "अर्जुन को 750 रुपये भेजे थे। उन्हें नहीं मिले और मेरे खाते से कट गए।",
          "2026-12-17 10:10", "asha", "634812340010", started=("meera", "2026-12-17 11:00")),
    _Case("Rohan Namuna", "Priya ko 3300 bheje, debit ho gaya par usko credit nahi hua.",
          "2026-12-17 15:55", "meera", "635012340013", started=("meera", "2026-12-17 16:10")),
    _Case("Kavita Kalpanik", "Tea stall machine showed failed. ₹89 was still taken from me.",
          "2026-12-18 09:20", "asha", "635112340014"),
    _Case("Meenal Kalpanik", "I do not have the reference number. About ₹700 went to a shop.",
          "2026-12-18 12:30", "meera", started=("asha", "2026-12-18 14:15")),
    # The reported reference has a wrong digit. Staff found the right payment later.
    _Case("Fatima Udaharan", "दवा की दुकान पर 2150.75 रुपये का भुगतान अटक गया है, मदद कीजिए।",
          "2026-12-18 17:05", "asha", "635212340061", linked=("635212340016", "2026-12-18 17:40"),
          started=("asha", "2026-12-18 17:20")),
    _Case("Arjun Namuna", "₹10,000 to Sunita debited at night. She has not received it.",
          "2026-12-19 09:45", "meera", "635212340015", started=("asha", "2026-12-19 10:20")),
    _Case("Sunita Namuna", "Recharge ke liye 999 do baar kate, ek baar ka bhi recharge nahi hua.",
          "2026-12-19 11:30", "asha", "635312340003"),
    _Case("Sunita Namuna", "Second recharge payment of ₹999 on the same morning also failed.",
          "2026-12-19 11:42", "asha", "635312340004"),
    _Case("Joseph Namuna", "पैसे कट गए, सामने वाले को नहीं मिले। संदर्भ संख्या साथ में दी है।",
          "2026-12-20 10:25", "meera", "600000000002", started=("meera", "2026-12-20 10:50")),
    _Case("Priya Kalpanik", "Deepak ko 450 bheje the lunch ke, uske paas nahi pahuche.",
          "2026-12-20 16:40", "asha", "635412340017"),
    _Case("Gurpreet Udaharan", "Paid ₹7,999 for books. Shop has no record of it, money is gone.",
          "2026-12-21 10:15", "meera", "635412340018", started=("meera", "2026-12-21 10:35")),
    _Case("Kavita Kalpanik", "Aadhi raat ko Imran ko 5000 bheje, kat gaye par mile nahi.",
          "2026-12-21 12:20", "asha", "635512340002"),
    _Case("Rohan Namuna",
          "Paid ₹2,400 to the shop on Monday, money gone, shop says not received.",
          "2026-12-21 17:50", "asha", "635512340001"),
    _Case("Zoya Kalpanik", "Money left my account yesterday for a taxi and the driver got nothing.",
          "2026-12-22 09:30", "meera"),
    _Case("Imran Udaharan", "रोहन को 2000 रुपये भेजे थे, अभी तक नहीं पहुँचे।",
          "2026-12-22 10:45", "asha", "635512340020"),
    _Case("Harish Udaharan", "Reference number galat ho sakta hai, 1100 rupaye atke hue hain.",
          "2026-12-22 14:10", "meera", "600000000003"),
]  # fmt: skip


def seed(db: Session, demo: DemoSettings, now: datetime | None = None) -> None:
    """Add what is missing. Runs in the caller's transaction.

    With `now`, the newest case is less than a week old. Without it, the times are as written.
    """
    shift = shift_for(now) if now else timedelta()
    passwords = {
        Role.STAFF: _checked("DEMO_STAFF_PASSWORD", demo.demo_staff_password.get_secret_value()),
        Role.APPROVER: _checked(
            "DEMO_APPROVER_PASSWORD", demo.demo_approver_password.get_secret_value()
        ),
    }
    for username, display_name, role in _USERS:
        user_id = _id("user", username)
        if _missing(db, User, user_id):
            db.add(
                User(
                    id=user_id,
                    username=username,
                    display_name=display_name,
                    role=role.value,
                    password_hash=hash_password(passwords[role]),
                )
            )
    for payment in _PAYMENTS:
        if _missing(db, Payment, _id("payment", payment.reference)):
            _add_payment(db, payment, shift)
    db.flush()
    for case in _CASES:
        if _missing(db, Case, _case_id(case)):
            _add_case(db, case, shift)


def shift_for(now: datetime) -> timedelta:
    """Whole weeks, because some complaints name the day of the week."""
    newest = max(_at(case.opened_at) for case in _CASES)
    return max(timedelta(), (now - newest) // timedelta(weeks=1) * timedelta(weeks=1))


def _checked(name: str, password: str) -> str:
    if not password.strip() or password.startswith("change-me"):
        raise SystemExit(f"Set {name} in .env to a password of your own first.")
    return password


def _id(kind: str, name: str) -> UUID:
    return uuid5(_IDS, f"{kind}:{name}")


def _case_id(case: _Case) -> UUID:
    return _id("case", case.opened_at)


def _missing(db: Session, model: type[Base], row_id: UUID) -> bool:
    return db.get(model, row_id) is None


def _at(india_time: str) -> datetime:
    return datetime.fromisoformat(india_time).replace(tzinfo=INDIA).astimezone(UTC)


def _add_payment(db: Session, payment: _Payment, shift: timedelta) -> None:
    payment_id = _id("payment", payment.reference)
    amount_paise = int(payment.rupees.replace(".", ""))
    paid_at = _at(payment.paid_at) + shift
    db.add(
        Payment(
            id=payment_id,
            reference=payment.reference,
            amount_paise=amount_paise,
            payment_type=payment.type.value,
            payer_name=payment.payer[0],
            payer_upi_id=f"{payment.payer[1]}@simbank",
            payee_name=payment.payee[0],
            payee_upi_id=f"{payment.payee[1]}@simbank",
            paid_at=paid_at,
        )
    )
    db.flush()

    credit = EventOutcome.SUCCEEDED if payment.credited else EventOutcome.FAILED
    events = [
        (PaymentEventKind.DEBIT, EventOutcome.SUCCEEDED, paid_at),
        (PaymentEventKind.CREDIT, credit, paid_at + timedelta(seconds=4)),
    ]
    if payment.reversal_failed_at:
        events.append(
            (
                PaymentEventKind.REVERSAL,
                EventOutcome.FAILED,
                _at(payment.reversal_failed_at) + shift,
            )
        )
    if payment.reversed_at:
        events.append(
            (PaymentEventKind.REVERSAL, EventOutcome.SUCCEEDED, _at(payment.reversed_at) + shift)
        )
    for kind, outcome, occurred_at in events:
        db.add(
            PaymentEventRow(
                id=_id("payment-event", f"{payment.reference}:{kind}"),
                payment_id=payment_id,
                kind=kind.value,
                outcome=outcome.value,
                amount_paise=amount_paise,
                occurred_at=occurred_at,
            )
        )


def _add_case(db: Session, case: _Case, shift: timedelta) -> None:
    known = {payment.reference for payment in _PAYMENTS}
    opened_at = _at(case.opened_at) + shift
    opener = _id("user", case.opened_by)

    history: list[tuple[datetime, UUID, audit.Details]] = [
        (opened_at, opener, CaseCreatedDetails(reported_payment_reference=case.reported))
    ]
    linked = (case.reported, case.opened_at) if case.reported in known else case.linked
    if linked and linked[0]:
        details = PaymentLinkedDetails(payment_reference=linked[0], previous_payment_reference=None)
        # Staff who link by hand have already started the case.
        linker = _id("user", case.started[0]) if case.linked and case.started else opener
        history.append((_at(linked[1]) + shift, linker, details))
    if case.started:
        history.append(
            (
                _at(case.started[1]) + shift,
                _id("user", case.started[0]),
                InvestigationStartedDetails(),
            )
        )
    history.sort(key=lambda event: event[0])

    status = CaseStatus.INVESTIGATING if case.started else CaseStatus.NEW
    row = Case(
        id=_case_id(case),
        reference=cases.next_reference(db),
        customer_name=case.customer,
        complaint=case.complaint,
        reported_payment_reference=case.reported,
        payment_id=_id("payment", linked[0]) if linked and linked[0] else None,
        status=status.value,
        assignee_id=_id("user", case.started[0]) if case.started else None,
        created_by_id=opener,
        created_at=opened_at,
        updated_at=history[-1][0],
    )
    db.add(row)
    db.flush()
    for occurred_at, actor_id, event_details in history:
        audit.record(
            db,
            event_details,
            case_id=row.id,
            actor_id=actor_id,
            request_id=_REQUEST_ID,
            occurred_at=occurred_at,
        )
