# 5. Host on Cloudflare

**Status.** Replaced by [decision 7](0007-free-hosting.md) before anything was deployed.

**Decision.** Serve the built frontend as Workers static assets. Run the backend's Docker image in
Cloudflare Containers, behind the same Worker, so the app and its API share one address.

**Why.** One address keeps the session cookie first-party and needs no cross-origin rules. A
container runs the backend as it runs locally, with no rewrite for the Python Workers runtime.

**Cost.** Containers need the paid Workers plan.
