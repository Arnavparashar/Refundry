# 1. Modular monolith

**Decision.** One backend, one frontend, one database. Modules own their tables and call each other
through services.

**Why.** A case change and its audit row must commit together, and so must a later refund and its
ledger entries. One database transaction gives that directly.

**Rejected.** Separate services: each would need its own way to keep changes consistent, for no gain
at this size.

**Cost.** The case list cannot sort by amount, because that would query another module's table.
