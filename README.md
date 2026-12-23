<div align="center">

<img src="docs/images/logo.svg" width="72" alt="">

# Refundry

**The money left. It never arrived.**

A refund desk for UPI payments that left the customer's account and never reached the receiver.

[![CI](https://github.com/Arnavparashar/Refundry/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Arnavparashar/Refundry/actions/workflows/ci.yml)
![React 19](https://img.shields.io/badge/React-19-27241f)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-27241f)
![PostgreSQL 18](https://img.shields.io/badge/PostgreSQL-18-27241f)

[Run it](#run-it) &nbsp;•&nbsp; [How it is built](#how-it-is-built) &nbsp;•&nbsp; [Refund rules](docs/RULES.md) &nbsp;•&nbsp; [Roadmap](docs/ROADMAP.md)

<img src="docs/images/landing.png" alt="The landing page follows one failed ₹2,400 payment to a shop and shows ₹2,800 owed after four late days">

</div>

Most failed payments reverse on their own. Refundry is for the ones that do not. Bank staff open a
case from a complaint, find the payment, and see what happened to the money and what is owed. Every
step goes into a history that cannot be edited.

> [!NOTE]
> **All data is simulated.** Every bank, person, payment and complaint here is invented. This is a
> portfolio project, not a product in use, and it makes no claim of regulatory compliance.

## A look inside

<table>
  <tr>
    <th width="50%">Every case in one list</th>
    <th width="50%">What happened, and what is owed</th>
  </tr>
  <tr>
    <td><a href="docs/images/case-list.png"><img src="docs/images/case-list.png" alt="The case list with customer, amount, status, age and assignee"></a></td>
    <td><a href="docs/images/case-detail.png"><img src="docs/images/case-detail.png" alt="A case: the payment was debited, the credit failed, and the refund is ten days late with ₹1,000 compensation"></a></td>
  </tr>
</table>

## What works

| Part | State |
|:---|:---|
| Cases: list, search, detail, new case | ✅ Working |
| Payment search and event timeline | ✅ Working |
| Refund, deadline and compensation rules | ✅ Working |
| Append-only case history | ✅ Working |
| Staff and approver roles, open to visitors without a password | ✅ Working |
| Approval by a second person | Not built yet |
| Double-entry ledger, paying each refund exactly once | Not built yet |
| Reading Hindi, English and Hinglish complaints with AI | Not built yet |

The unbuilt parts have typed interfaces in the backend and are labelled "Not built yet" in the app.

## How it is built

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
|:---|:---|
| Frontend | React, TypeScript, Vite, TanStack Query, React Router, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Database | PostgreSQL |
| Checks | pytest, Vitest, Ruff, mypy, ESLint, Prettier, GitHub Actions |

### Design choices

| Choice | How it is kept |
|:---|:---|
| **History cannot be rewritten** | The API's database role has no right to update or delete case history. Each history row commits with the change it records. |
| **One payment, one case** | A unique constraint stops two cases claiming the same payment, even at the same moment. |
| **Fixed rules decide what is owed** | A small pure function, tested against worked examples. If a record contradicts itself, the app shows no amount and asks staff to check it. |
| **Money is integer paise** | No floating-point amounts in the API, database or screens. |
| **Permissions are checked on the server** | Tests call every protected endpoint as staff, as an approver and with no session. |
| **The API schema is the contract** | Frontend types are generated from it, and CI fails if they differ. |
| **Dates follow India** | Times are stored in UTC and dates worked out in `Asia/Kolkata`, so a payment at 00:30 belongs to that day. |

The reasoning and trade-offs are in the [decision records](docs/decisions).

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

<details>
<summary><b>Develop it</b></summary>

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

</details>

<details>
<summary><b>Run the checks</b></summary>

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
[CI](.github/workflows/ci.yml) runs the same checks on every push and starts
the Docker version.

</details>

## Find your way around

| Where | What |
|:---|:---|
| [`backend/`](backend) | API, database migrations, simulated data and tests |
| [`frontend/`](frontend) | Screens and tests |
| [`evals/`](evals) | Plan for measuring complaint reading |
| [Product](docs/PRODUCT.md) | Who it is for and what each screen does |
| [Architecture](docs/ARCHITECTURE.md) | Modules, data, API, sessions and logs |
| [Refund rules](docs/RULES.md) | The RBI turnaround rules the app applies, with worked examples |
| [Roadmap](docs/ROADMAP.md) | What comes next, in order |

## Known limits

- Everyone who opens a demo shares the same data, so visitors see the cases others add.
- Login attempts are counted in memory, so the limit is correct for one API process only.
- The case list cannot be sorted by amount, because amounts belong to the payments module.
- One simulated bank holds both sides of every payment.
