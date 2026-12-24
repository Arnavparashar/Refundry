# Architecture

A modular monolith: one FastAPI backend, one React frontend, one PostgreSQL database.

```mermaid
flowchart LR
    UI[React app] -->|JSON, session cookie| API[FastAPI]
    API --> auth & cases & payments & audit
    cases --> payments
    cases --> audit
    cases --> rules
    auth & cases & payments & audit --> DB[(PostgreSQL)]
    rules --> payments
    refunds -.-> rules
    refunds -.-> ledger
    intake_ai -.-> cases
```

Dotted parts are typed interfaces only.

## Modules

Each module owns its tables. Other modules call its service and never read its tables. A database
foreign key across modules is allowed; a query across them is not, with one exception.

The case list is filtered and sorted by deadline, which depends on the payment. Loading every case to
do that would get slower as cases pile up, so `payments/conditions.py` offers ready-made SQL conditions
and `cases` puts them in its own query. The day limits still come from `rules`, and a test checks that
each group matches what the rules say about every case in it.

| Module | Owns | Does |
|---|---|---|
| `auth` | `users`, `sessions` | Login, logout, current user, role checks |
| `payments` | `payments`, `payment_events` | Lookup and timeline. Read-only through the API |
| `cases` | `cases` | Create, list, start, link a payment |
| `audit` | `case_events` | Append and read a case's history |
| `rules` | nothing | Works out the refund, deadline and compensation from a payment |
| `refunds`, `ledger`, `intake_ai` | nothing yet | Interface only |

A payment response shows which case holds it, but `cases` owns that fact. `payments` declares the
lookup it needs as a small protocol, `cases` implements it, and `main.py` connects them. Imports only
go from `cases` to `payments`.

Inside a module: `routes.py`, `schemas.py`, `service.py`, `repository.py`, `models.py`.

## Data

- Primary keys are UUIDs. People use references: cases `RF-000123`, payments a 12-digit number.
- Money is a `BIGINT` of paise. Times are `TIMESTAMPTZ` in UTC.
- `payments`: reference (unique), amount, type (`PERSON`, `MERCHANT`), payer and payee name, payer
  and payee UPI ID, time of payment.
- `payment_events`: kind (`DEBIT`, `CREDIT`, `REVERSAL`), outcome (`SUCCEEDED`, `FAILED`), amount,
  time. A payment has at most one successful event of each kind.
- `cases`: reference, customer name, complaint, reported payment reference, linked payment, status,
  assignee, creator, times. **A payment can be linked to one case only**, so two cases can never
  claim the same refund.
- `case_events`: case, actor, kind (`CASE_CREATED`, `INVESTIGATION_STARTED`, `PAYMENT_LINKED`),
  details, request ID, time.

UPI IDs are masked by the server (`ra***@simbank`) in every API response and log.

## Database roles

`refundry_owner` owns the schema and runs migrations. The API connects as `refundry_app`, which has
no right to update, delete or truncate `case_events`.

## Case status

`NEW → INVESTIGATING` is the only move allowed now. `AWAITING_APPROVAL`, `APPROVED`, `REFUNDED`,
`REJECTED` and `CLOSED` exist as values, and the server refuses to enter them.

- Starting a case makes that person the assignee.
- A payment can be linked or replaced while a case is `NEW` or `INVESTIGATING`.
- Creating a case with a reference that matches a payment links it. If nothing matches, the case is
  still created and keeps the reported reference. If the payment already belongs to another case, the
  request fails with `PAYMENT_ALREADY_LINKED` and names that case, so staff continue there.
- Linking the payment a case already has changes nothing and adds no history.

## API

Base path `/api/v1`. The OpenAPI schema (`backend/openapi.json`) is the contract; frontend types
are generated from it.

| Method | Path | Who |
|---|---|---|
| POST | `/auth/login` | Anyone |
| POST | `/auth/demo` | Anyone, when `DEMO_ACCESS` is on |
| POST | `/auth/logout` | Signed in |
| GET | `/auth/me` | Signed in |
| GET | `/cases` | Signed in |
| POST | `/cases` | Staff |
| GET | `/cases/{id}` | Signed in |
| POST | `/cases/{id}/start` | Staff |
| POST | `/cases/{id}/payment` | Staff |
| GET | `/cases/{id}/events` | Signed in |
| GET | `/payments` | Signed in |
| GET | `/payments/{id}` | Signed in |
| GET | `/health/live`, `/health/ready` (no base path) | Anyone |

- **Lists** take `page` (from 1) and `page_size` (25, at most 100) and return `items`, `page`,
  `page_size`, `total`.
- **Case list** also takes `q` (case reference, customer or reported payment reference), `status`
  (repeatable), `group` (`LATE`, `ON_TIME`, `NO_PAYMENT`, `RETURNED`), `sort` (`created_at`,
  `reference`, `customer_name`, `status`, `deadline`) and `order` (`asc`, `desc`). Each case carries
  its refund answer, and `groups` counts the cases in each group. It does not sort by amount.
- **Payment search** takes `reference`, `amount_paise` and `date` (an India calendar date), and
  needs at least one.

Every error has one shape:

```json
{
  "error": {
    "code": "PAYMENT_ALREADY_LINKED",
    "message": "That payment is already linked to case RF-000012.",
    "request_id": "…",
    "fields": [{ "field": "reference", "message": "…" }]
  }
}
```

| Status | Codes |
|---|---|
| 401 | `NOT_AUTHENTICATED`, `INVALID_CREDENTIALS` |
| 403 | `FORBIDDEN`, `CSRF_FAILED` |
| 404 | `CASE_NOT_FOUND`, `PAYMENT_NOT_FOUND`, `NOT_FOUND` |
| 405 | `METHOD_NOT_ALLOWED` |
| 409 | `INVALID_TRANSITION`, `PAYMENT_ALREADY_LINKED` |
| 422 | `VALIDATION_FAILED` (also for an ID that is not a UUID) |
| 429 | `TOO_MANY_ATTEMPTS`, `TOO_MANY_REQUESTS` (with `Retry-After`) |
| 500, 503 | `INTERNAL_ERROR`, `NOT_READY` |

## Sessions and CSRF

- Login sets a random session token in a `Secure`, `HttpOnly`, `SameSite=Lax` cookie. The database
  stores only its SHA-256 hash. Sessions end after 8 hours or at logout.
- Login and `/auth/me` return a `csrf_token` tied to the session. Every state-changing request sends
  it in `X-CSRF-Token`. Login has no session yet, so it checks the `Origin` header instead.
- After 5 failed logins in 15 minutes, a username and address pair is locked out for the rest of the
  window. Counters are in memory, which is correct for one API process only.

- With `DEMO_ACCESS` on, `/auth/demo` starts the same kind of session without a password, and the app
  uses it on arrival. It is off by default. See
  [decision 6](decisions/0006-open-demo.md).

## Limits and the nightly reset

- One address may send 300 API requests a minute, of which 30 may be changes. An IPv6 /64 counts as
  one address. `VISITOR_REQUESTS_PER_MINUTE` and `VISITOR_CHANGES_PER_MINUTE` change this. Counters
  are in memory, like the login limit.
- `python -m refundry.manage reset` deletes every case and payment and loads the simulated data, in
  one transaction. `--every-night` keeps running and does it at 03:00 India time.
- It also moves every simulated date forward by whole weeks, so the newest case is less than a week
  old and complaints that name a weekday stay true.
- It needs the owner's password, which the API never has, and refuses to run unless `DEMO_ACCESS` is
  on. In Docker it is the `reset` service, started only with `--profile demo`.

## Requests and logs

Each request gets an ID, returned in `X-Request-ID`, in errors, in logs and in audit rows. Logs are
JSON and never contain passwords, tokens, complaint text or full UPI IDs.

## Running in Docker

`compose.yaml` has these services:

| Service | Job |
|---|---|
| `db` | PostgreSQL |
| `setup` | Creates the API's database role, migrates, loads the simulated data and exits |
| `reset` | Restores the demo each night. Off unless `--profile demo` is given |
| `api` | The backend. It has no published port and never receives the owner's password |
| `web` | nginx. Serves the built app and passes `/api` and `/health` to the backend |

`web` sets the visitor's address itself, so the login limit cannot be avoided by sending a false one.

## Running on free hosting

A Cloudflare Worker takes the place of `web`, and the API runs on Render, where anyone can reach it
directly. So with `PROXY_KEY` set, the API answers only requests that carry that key, and trusts the
visitor's address sent with it. Only `/health/live` stays open. The app waits up to two minutes or so
for a sleeping server and says why. See [DEPLOY.md](DEPLOY.md).
