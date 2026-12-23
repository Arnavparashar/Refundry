# 6. Open the demo without a login

**Decision.** The app has no login page. When `DEMO_ACCESS` is on, a visitor gets a staff session on
arrival and can switch to approver.

**Why.** People come to look at the project, and all its data is simulated. A password would only
turn them away.

**What stays.** Sessions, CSRF checks and role checks work as before: an approver still cannot change
a case. The setting is off by default, and the API keeps its password sign-in.

**Cost.** Visitors share one set of data and can read what others type. Before the app goes online it
needs a regular reset to the simulated data and a limit on requests per visitor.
