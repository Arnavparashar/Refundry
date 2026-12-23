# Ledger

**Not built yet.** This folder holds types only. Nothing records or moves money.

It will pay each approved refund exactly once, using simulated accounts.

- **Input:** a `Posting`: entries that balance, and a key naming the payment.
- **Output:** the `PostedTransaction`. Repeating a posting returns the first one.
- **Errors:** `InvalidPostingError`, `UnknownAccountError`, `IdempotencyConflictError`. All are kinds
  of `LedgerError`.

Rules it must keep:

- Debits equal credits in every transaction.
- Entries are never changed or deleted. A mistake is corrected with a new, opposite posting.
- A unique key in the database stops a second payment, even when two requests arrive at once.
- Money is integer paise.
