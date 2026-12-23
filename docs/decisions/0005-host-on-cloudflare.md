# 5. Host on Cloudflare

**Status.** Chosen. Nothing is deployed yet.

**Decision.** Serve the built frontend as Workers static assets. Run the backend's Docker image in
Cloudflare Containers, behind the same Worker, so the app and its API share one address.

**Why.** One address keeps the session cookie first-party and needs no cross-origin rules. A
container runs the backend as it runs locally, with no rewrite for the Python Workers runtime.

**Cost.** Containers need the paid Workers plan. Login and visitor limits are counted in memory, so only one
backend instance may run until they move to the database.

**Open.** Neon refuses passwords that are already hashed, which is how `manage setup` sends the API
role's, so setup needs a change to run there. The API must be given the real visitor address, or everyone shares one limit. The nightly
reset needs a scheduled job with the owner's password. Cloudflare does not run PostgreSQL itself, so the database needs another provider. It must
allow a second role with limited rights, which the append-only history depends on.
