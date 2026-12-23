# Refundry

[![CI](https://github.com/Arnavparashar/Refundry/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Arnavparashar/Refundry/actions/workflows/ci.yml)

A refund desk for UPI payments that left the customer's account and never reached the receiver.

Most failed payments reverse on their own. Refundry is for the ones that do not. Bank staff open a
case from a complaint, find the payment, and see what happened to the money and what is owed. Every
step goes into a history that cannot be edited.

> **All data is simulated.** Every bank, person, payment and complaint here is invented. This is a
> portfolio project, not a product in use, and it makes no claim of regulatory compliance.

![A case: the payment was debited, the credit failed, and the refund is ten days late with ₹1,000 compensation](docs/images/case-detail.png)

## Status

| Part | State |
|---|---|
| Staff and approver roles, open to visitors without a password | Working |
| Case list, case detail, new case | Working |
| Payment search and event timeline | Working |
| Append-only case history | Working |
| Refund, deadline and compensation rules | Working |
| Approval by a second person | Not built yet |
| Double-entry ledger, paying each refund exactly once | Not built yet |
| Reading Hindi, English and Hinglish complaints with AI | Not built yet |

The unbuilt parts have typed interfaces in the backend and are labelled "Not built yet" in the app.
The order of work is in the [roadmap](docs/ROADMAP.md).

## Design choices

- **History cannot be rewritten.** The API connects to PostgreSQL as a role with no right to update
  or delete case history. Each history row commits in the same transaction as the change it records.
- **One payment, one case.** A unique constraint stops two cases from claiming the same payment, even
  when two people link it at the same moment.
- **Fixed rules decide what is owed.** The refund, deadline and compensation come from the payment
  record and a small pure function tested against worked examples. If a record contradicts itself,
  the app shows no amount and asks staff to check it.
- **Money is integer paise.** There are no floating-point amounts in the API, database or screens.
- **Permissions are checked on the server.** Tests call every protected endpoint as staff, as an
  approver and signed out.
- **The API schema is the contract.** Frontend types are generated from it, and CI fails if they
  differ.
- **Dates follow India.** Times are stored in UTC, and calendar dates are worked out in
  `Asia/Kolkata`. A payment at 00:30 in India belongs to that day, not the day before.

The reasoning and trade-offs are in the [decision records](docs/decisions).

## Architecture

```mermaid
flowchart LR
    UI["React app"] -->|"JSON, session cookie"| auth
    UI --> cases
    UI --> payments
    subgraph backend["FastAPI backend"]
        auth
        cases --> payments
        cases --> audit
        cases --> rules
    end
    backend --> DB[("PostgreSQL")]
```

One backend, split into modules that own their tables and call each other through services.

| Layer | Built with |
|---|---|
| Frontend | React, TypeScript, Vite, TanStack Query, React Router, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Database | PostgreSQL |
| Checks | pytest, Vitest, Ruff, mypy, ESLint, Prettier, GitHub Actions |

## Run it

You need [Docker](https://docs.docker.com/get-started/get-docker/). The commands are for Windows
PowerShell.

```powershell
git clone https://github.com/Arnavparashar/Refundry.git
cd Refundry
Copy-Item .env.example .env
```

Open `.env` and replace every value that starts with `change-me`. Then start everything:

```powershell
docker compose up -d --build --wait
```

Open <http://localhost:8080>. There is no login page: visitors start as staff and can switch to
approver at the top. Setting `DEMO_ACCESS=false` in `.env` closes this, and then only the API's
password sign-in works.

Stop it with `docker compose down`. Your data is kept.

## Develop it

You also need [uv](https://docs.astral.sh/uv/getting-started/installation/) and
[Node.js 24](https://nodejs.org/). Create `.env` as above, then start the database and the API:

```powershell
docker compose up -d --wait db
cd backend
uv sync
uv run python -m refundry.manage setup
uv run python -m refundry.manage seed
uv run python -m uvicorn refundry.main:app --port 8000 --no-proxy-headers
```

Start the app in a second terminal, then open <http://localhost:5173>:

```powershell
cd frontend
npm ci
npm run dev
```

## Run the checks

```powershell
# in backend, with the database running
uv run ruff check .
uv run ruff format --check .
uv run python -m mypy
uv run python -m pytest

# in frontend
npm run lint
npm run format:check
npm run typecheck
npm test
npm run build
npx playwright install chromium   # once
npm run test:e2e
```

The integration and end-to-end tests run on PostgreSQL, each in its own temporary database. The
end-to-end tests drive the built app in a browser against the real API.
[CI](.github/workflows/ci.yml) runs the same checks on every push,
and starts the Docker version.

## Project layout

```text
backend/    API, database migrations, simulated data and tests
frontend/   Screens and tests
docs/       Product, architecture, refund rules, roadmap and decisions
evals/      Plan for measuring complaint reading
```

## Known limits

- Everyone who opens a demo shares the same data, so visitors see the cases others add.
- Login attempts are counted in memory, so the limit is correct for one API process only.
- The case list cannot be sorted by amount, because amounts belong to the payments module.
- One simulated bank holds both sides of every payment.

## Documents

- [Product](docs/PRODUCT.md): who it is for and what each screen does
- [Architecture](docs/ARCHITECTURE.md): modules, data, API, sessions and logs
- [Refund rules](docs/RULES.md): the RBI turnaround rules the app applies, with worked examples
- [Roadmap](docs/ROADMAP.md) and [decisions](docs/decisions)
