# Refunds

**Not built yet.** This folder holds types only. Nothing submits or approves a refund.

It will take a case from investigation to an approved refund.

- **Input:** a case or refund ID and the person acting. A rejection also needs a reason.
- **Output:** the `Refund` and its status.
- **Errors:** all are kinds of `RefundError`, listed in `interface.py`.

Rules it must keep:

- Amounts come from `rules`, never from the caller.
- Nobody approves or rejects a refund they submitted. The server and the database both check this.
- Compensation can grow each day, so approval checks that the submitted amount is still right.
- Two approvers acting at once produce one decision.
