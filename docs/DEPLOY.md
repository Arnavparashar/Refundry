# Put the demo online for free

Live at <https://refundry.arnavparashar.workers.dev>. Reasons and trade-offs are in [decision 7](decisions/0007-free-hosting.md).

| Part | Where | File |
|---|---|---|
| Website, and the way in to the API | Cloudflare Workers, free plan | `frontend/wrangler.jsonc` |
| API | Render, free plan, Singapore | `render.yaml` |
| Database | Neon, free plan, Singapore | none |
| Setup and nightly reset | GitHub Actions | `.github/workflows/demo-database.yml` |

**Do not add a payment card to Render.** Without one it pauses the service at the free limits. With
one it can charge for extra traffic.

Never put a password in chat, in a file here or in a commit. Paste each one only where a step says.

## 1. Database

1. In Neon, create a project with PostgreSQL 18 in Singapore. Keep the names it suggests: the
   database `neondb` and the role `neondb_owner`.
2. Open **Connect** and turn connection pooling off. You need the host, which has no `-pooler` in it,
   and the password.
3. Make a password for the API's own role. This puts one on the clipboard:

   ```powershell
   $bytes = New-Object byte[] 32
   [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
   [BitConverter]::ToString($bytes).Replace("-", "").ToLower() | Set-Clipboard
   ```

   Keep it in a password manager. Steps 2 and 3 both need it.

## 2. Setup and nightly reset

In the GitHub repository, open **Settings > Secrets and variables > Actions** and add:

| Kind | Name | Value |
|---|---|---|
| Secret | `DEMO_DB_OWNER_PASSWORD` | Neon's password for `neondb_owner` |
| Secret | `DEMO_DB_APP_PASSWORD` | The password you made |
| Variable | `DEMO_DB_HOST` | Neon's host |

Then open **Actions > Demo database > Run workflow**. It creates the tables and loads the simulated
data. From then on it runs every night at about 03:00 India time and deletes every case.

GitHub turns off scheduled workflows in a public repository after 60 days without activity. Turn it
back on from the same page.

## 3. API

In Render, choose **New > Blueprint** and pick this repository. It asks for:

| Name | Value |
|---|---|
| `DB_HOST` | Neon's host |
| `DB_APP_PASSWORD` | The password you made |
| `ALLOWED_ORIGINS` | `https://refundry.<your Workers subdomain>.workers.dev` |

When it is live, note its address and copy the `PROXY_KEY` it made from **Environment**.

## 4. Website

If Render's address is not `https://refundry-api.onrender.com`, change `API_URL` in
`frontend/wrangler.jsonc` first. Then:

```powershell
cd frontend
npm ci
npx wrangler login
npm run deploy
npx wrangler secret put PROXY_KEY   # paste Render's value
```

In Cloudflare's dashboard instead, add it with the type **Secret**. A plain variable is removed by the
next deploy.

## 5. Check it before sharing the link

- Opening a case, starting one and switching role all work.
- `https://<Render's address>/api/v1/cases` answers `FORBIDDEN`.
- After 20 quiet minutes, the landing page still opens at once, and the desk opens after the wait.
- The **Demo database** workflow ran overnight.

## Try it without any account

With an API running on port 8000 and the same `PROXY_KEY` set for it, put this in
`frontend/.dev.vars`, then run `npx vite build` and `npx wrangler dev`:

```
API_URL=http://127.0.0.1:8000
PROXY_KEY=<the same value>
```

Set the API's `ALLOWED_ORIGINS` to `http://localhost:8787`.
