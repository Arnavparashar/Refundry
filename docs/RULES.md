# Refund rules

The `rules` module applies these to the linked payment, and the case page shows the result.

Source: RBI circular DPSS.CO.PD No.629/02.01.014/2019-20, 20 September 2019, in force from
15 October 2019: https://rbi.org.in/Scripts/NotificationUser.aspx?Id=11693&Mode=0

Opened and checked against the table below on 23 December 2026. Whether a later circular changes it
was not confirmed.

| Case | Reversal due by | After that |
|---|---|---|
| Person to person: debited, receiver not credited | T + 1 day | ₹100 a day |
| Payment to merchant: debited, merchant not confirmed | T + 5 days | ₹100 a day |

- T is the calendar date of the transaction.
- Compensation is due without the customer asking.
- Payment type comes from the payment record, never from the complaint text.
- These times are outer limits, not targets.
- NPCI's 15-day response window covers fraud and wrong-credit chargebacks. It does not apply here.

## Worked examples

All paid on Monday 21 December 2026. Each one is a test.

| Type | Reversed on | Days late | Compensation |
|---|---|---:|---:|
| Merchant | 26 December | 0 | ₹0 |
| Merchant | 27 December | 1 | ₹100 |
| Merchant | 30 December | 4 | ₹400 |
| Person | 22 December | 0 | ₹0 |
| Person | 30 December | 8 | ₹800 |

## Edge case: midnight

A payment at 00:30 IST on 21 December is stored as 19:00 UTC on 20 December. T is 21 December, the
India date.

## When there is no amount

- **The payment did not fail:** the payer was never debited, or the receiver was credited.
- **The record contradicts itself:** it was reversed before it was paid, reversed for a different
  amount, or both credited and reversed. Staff check it by hand.

A payment that has not reversed is worked out as if it were refunded today, so the amount can grow
each day until it is paid. Records do not say whether compensation was paid, so the app says so.

## Simplification

One simulated bank holds both sides of every payment, so the project does not model which bank must
reverse it. The circular puts the reversal on the beneficiary's bank.
