# 7. Host the demo for free

**Status.** Prepared. Nothing is deployed yet. The steps are in [DEPLOY.md](../DEPLOY.md).

**Decision.** Keep the website on Cloudflare Workers, and run the backend's Docker image on Render
and PostgreSQL on Neon, all on free plans. The Worker passes `/api` on to Render, so the app and its
API still share one address. GitHub Actions sets up the database and resets it each night.

**Why.** The demo must cost nothing. The landing page needs no server, so it opens at once even when
Render is asleep. Render runs the same image as Docker does here, so moving elsewhere is a small job.

**Cost.** Render's free service sleeps after 15 quiet minutes and takes about a minute to wake. The
landing page wakes it early, and the desk says why it is slow. There is one small instance, which
also keeps the in-memory limits correct.

**Security.**

- Anyone can reach Render's address directly. The API there refuses every request without the
  Worker's `PROXY_KEY`, except its health check, and takes the visitor's address from the Worker.
- Neon refuses hashed passwords, so setup sends the API role's password as it is. The connection is
  encrypted and the server's certificate is checked.
- The owner's password is held only by GitHub Actions, never by the API.
