# 2. Server-side sessions

**Decision.** A random token in an HTTP-only cookie, with its hash stored in PostgreSQL.

**Why.** Logout and account changes take effect at once, and page scripts cannot read the token.

**Rejected.** JWTs in the browser: they stay valid until they expire unless the server keeps a list,
which is a session table again.

**Cost.** One extra query per request, and state-changing requests need CSRF protection.
