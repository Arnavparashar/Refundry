# Product

Refundry is an internal desk for UPI payments that were debited from a customer but never reached
the receiver, and that did not reverse on time by themselves.

All payments, people and complaints in this project are simulated.

## Users

| Role | Can | Cannot |
|---|---|---|
| Staff | Open a case, start work on it, link a payment, read everything | Approve |
| Approver | Read everything. Later: approve or reject | Create or change a case, or approve one they submitted |

## Version one

1. Staff opens a case from a complaint.
2. The system finds the payment and shows its debit, credit and reversal events.
3. Code works out the refund, deadline and compensation.
4. An approver approves it.
5. A double-entry ledger pays it exactly once.
6. An AI step reads Hindi, English and Hinglish complaints and pulls out the amount, date and payee.
7. A results page reports wrong refunds, missed deadlines and misread complaints against a keyword
   baseline.

Steps 1 to 3 are built. The rest is in the [roadmap](ROADMAP.md).

Out of scope for version one: fraud claims, wrong credits, chargebacks and screenshots.

## Screens

| Screen | Shows |
|---|---|
| Landing | What the app is for, an animated walk through one payment, the refund on three different days, what the app answers when something goes wrong, and which steps are not built yet. |
| Case list | Most overdue first. Reference, customer, amount, what is owed today, days late or left, status, age, assignee. Groups with counts: past deadline, within deadline, no payment linked, money returned. Search, status filter, sort, pagination, all kept in the URL |
| Case detail | Complaint, linked payment, payment timeline, refund and compensation, audit history. Panels for approval and complaint reading say "Not built yet" |
| New case | Customer name, complaint, optional payment reference |

A case has a customer name of its own because it can be opened before any payment is found.
Amount and payment type come only from the linked payment. Without one they read "No payment linked".

There is no login page. A visitor starts as staff and can switch to approver in the header.

Every screen has loading, empty, error and no-permission states, works by keyboard, and never shows
status by colour alone.
