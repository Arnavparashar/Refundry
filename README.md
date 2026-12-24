<div align="center">

<img src="docs/images/logo.svg" width="72" alt="">

# Refundry

**The money left. It never arrived.**

A refund desk for UPI payments that left the customer's account and never reached the receiver.

[![CI](https://github.com/Arnavparashar/Refundry/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Arnavparashar/Refundry/actions/workflows/ci.yml)
![React 19](https://img.shields.io/badge/React-19-27241f)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-27241f)
![PostgreSQL 18](https://img.shields.io/badge/PostgreSQL-18-27241f)

<a href="https://refundry.arnavparashar.workers.dev"><img src="https://img.shields.io/badge/Open_the_live_demo-ff9142?style=for-the-badge" alt="Open the live demo"></a>

No sign-up or password. The first visit can take about a minute while the free server starts.

[Run it](#run-it) &nbsp;•&nbsp; [How it is built](#how-it-is-built) &nbsp;•&nbsp; [Refund rules](docs/RULES.md) &nbsp;•&nbsp; [Roadmap](docs/ROADMAP.md)

<a href="https://refundry.arnavparashar.workers.dev"><img src="docs/images/landing.png" alt="The landing page: the money left, it never arrived"></a>

<br><br>

</div>

Most failed payments reverse on their own. Refundry is for the ones that do not. Bank staff open a
case from a complaint, find the payment, and see what happened to the money and what is owed. Every
step goes into a history that cannot be edited.

> [!NOTE]
> **All data is simulated.** Every bank, person, payment and complaint here is invented. This is a
> portfolio project, not a product in use, and it makes no claim of regulatory compliance.

## Try it

Open the [live demo](https://refundry.arnavparashar.workers.dev), then:

1. **Search for "Rohan" and open a case.** See where the money stopped, the deadline and what is owed.
2. **Choose "Start investigating" on a new case.** The case is assigned to you and the step joins its history.
3. **Add a case with "New case".** Then find its payment and link it.
4. **Switch to "Approver" at the top.** Approvers can read cases but not change them.

Change anything you like. The simulated data is loaded fresh every night.

## How it works

<img src="docs/images/simulation.gif" alt="An animation in seven steps: Rohan pays ₹2,400, the shop's bank refuses it, the deadline passes, staff open a case, they find the payment, and the rules work out ₹2,800. The last step, approval, is marked as not built yet">

## A look inside

**One case: what happened to the money, and what is owed**

<img src="docs/images/case-detail.png" alt="A case: the payment was debited, the credit failed, and the refund is ten days late with ₹1,000 compensation">

**Every case in one list**

<img src="docs/images/case-list.png" alt="The case list with customer, amount, status, age and assignee">

## What works

<table>
  <tr><th align="left" width="580">Part</th><th align="left" width="260">State</th></tr>
  <tr><td>Cases: list, search, detail, new case</td><td>✅ Working</td></tr>
  <tr><td>Payment search and event timeline</td><td>✅ Working</td></tr>
  <tr><td>Refund, deadline and compensation rules</td><td>✅ Working</td></tr>
  <tr><td>Append-only case history</td><td>✅ Working</td></tr>
  <tr><td>Staff and approver roles, open to visitors without a password</td><td>✅ Working</td></tr>
  <tr><td>Approval by a second person</td><td>Not built yet</td></tr>
  <tr><td>Double-entry ledger, paying each refund exactly once</td><td>Not built yet</td></tr>
  <tr><td>Reading Hindi, English and Hinglish complaints with AI</td><td>Not built yet</td></tr>
</table>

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

<table>
  <tr><th align="left" width="260">Layer</th><th align="left" width="580">Built with</th></tr>
  <tr><td>Frontend</td><td>React, TypeScript, Vite, TanStack Query, React Router, Tailwind CSS</td></tr>
  <tr><td>Backend</td><td>Python, FastAPI, Pydantic, SQLAlchemy, Alembic</td></tr>
  <tr><td>Database</td><td>PostgreSQL</td></tr>
  <tr><td>Checks</td><td>pytest, Vitest, Ruff, mypy, ESLint, Prettier, Playwright, GitHub Actions</td></tr>
  <tr><td>Live demo</td><td>Cloudflare Workers, Render, Neon</td></tr>
</table>

### Where the live demo runs

```mermaid
flowchart LR
    V["Visitor"] --> W["Cloudflare Worker<br>website and API proxy"]
    W -->|"secret key"| A["Render<br>FastAPI in Docker"]
    A -->|"TLS"| N[("Neon<br>PostgreSQL")]
    G["GitHub Actions<br>nightly reset"] --> N
```

The website and API share one address, so the session cookie stays first-party. The API refuses requests
that did not come through the Worker. It all runs on free plans, and [decision 7](docs/decisions/0007-free-hosting.md)
explains the trade-offs.

### Design choices

<table>
  <tr><th align="left" width="260">Choice</th><th align="left" width="580">How it is kept</th></tr>
  <tr><td><b>History cannot be rewritten</b></td><td>The API's database role has no right to update or delete case history. Each history row commits with the change it records.</td></tr>
  <tr><td><b>One payment, one case</b></td><td>A unique constraint stops two cases claiming the same payment, even at the same moment.</td></tr>
  <tr><td><b>Fixed rules decide what is owed</b></td><td>A small pure function, tested against worked examples. If a record contradicts itself, the app shows no amount and asks staff to check it.</td></tr>
  <tr><td><b>Money is integer paise</b></td><td>No floating-point amounts in the API, database or screens.</td></tr>
  <tr><td><b>Permissions are checked on the server</b></td><td>Tests call every protected endpoint as staff, as an approver and with no session.</td></tr>
  <tr><td><b>The API schema is the contract</b></td><td>Frontend types are generated from it, and CI fails if they differ.</td></tr>
  <tr><td><b>Dates follow India</b></td><td>Times are stored in UTC and dates worked out in <code>Asia/Kolkata</code>, so a payment at 00:30 belongs to that day.</td></tr>
</table>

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

Stop it with `docker compose down`. Your data is kept. To run it as a public demo, add
`--profile demo` after `docker compose`: every case is then deleted at 03:00 India time and the
simulated data loaded again.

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

<table>
  <tr><th align="left" width="260">Where</th><th align="left" width="580">What</th></tr>
  <tr><td><a href="backend"><code>backend/</code></a></td><td>API, database migrations, simulated data and tests</td></tr>
  <tr><td><a href="frontend"><code>frontend/</code></a></td><td>Screens and tests</td></tr>
  <tr><td><a href="evals"><code>evals/</code></a></td><td>Plan for measuring complaint reading</td></tr>
  <tr><td><a href="docs/PRODUCT.md">Product</a></td><td>Who it is for and what each screen does</td></tr>
  <tr><td><a href="docs/ARCHITECTURE.md">Architecture</a></td><td>Modules, data, API, sessions and logs</td></tr>
  <tr><td><a href="docs/RULES.md">Refund rules</a></td><td>The RBI turnaround rules the app applies, with worked examples</td></tr>
  <tr><td><a href="docs/DEPLOY.md">Put it online</a></td><td>Free hosting, step by step</td></tr>
  <tr><td><a href="docs/ROADMAP.md">Roadmap</a></td><td>What comes next, in order</td></tr>
</table>

## Known limits

- Everyone who opens a demo shares the same data, so visitors see the cases others add until
  the nightly reset.
- Login attempts and requests are counted in memory, so the limits are correct for one API process only.
- The case list cannot be sorted by amount, because amounts belong to the payments module.
- The live demo sleeps after 15 quiet minutes, so the next visitor waits while it starts.
- One simulated bank holds both sides of every payment.
