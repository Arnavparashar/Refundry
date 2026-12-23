# Refund rules

**Not built yet.** This folder holds types only. Nothing calculates a refund.

It will work out the refund, the date a reversal was due and the compensation, using the rules and
worked examples in [docs/RULES.md](../../../../../docs/RULES.md).

- **Input:** `PaymentFacts` from the payment record, and the date the refund would be made.
- **Output:** `Assessment`: refund, due date, days late and compensation, with the rule that applied.
- **Errors:** `NotAFailedPaymentError`, `InconsistentPaymentError`. Both are kinds of `RulesError`.

It must stay pure: no database, no clock, no AI. Money is integer paise. The caller turns UTC times
into India dates before calling it.
