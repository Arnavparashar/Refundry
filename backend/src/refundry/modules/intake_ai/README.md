# Complaint reading

**Not built yet.** This folder holds types only. Nothing reads a complaint, and no provider has been
chosen.

It will pull facts out of a Hindi, English or Hinglish complaint so staff can find the payment
faster. Staff check the facts before using them.

## Input

`Complaint`: the text, and the date it was received in India, which is needed to resolve words like
"Monday".

The text is untrusted. Anything in it that looks like an instruction is data and is never followed.

## Output

`ComplaintFacts`: amount in paise, payment date, payee and 12-digit payment reference.

- A fact the complaint does not give is `None`. It is never guessed.
- Each fact carries the exact quote it came from. The types reject a blank quote. They cannot see
  the complaint, so the reader must check that the quote occurs in it.
- `review_reasons` says why staff must look closely. A result with no facts must include
  `NOTHING_FOUND`.

There is no confidence score. A number would look measured, but nothing has been measured to show
what 0.8 means here. A named reason tells staff what to check. A score can be added if evals show
that it predicts mistakes.

An empty `review_reasons` means no known problem. It does not mean the facts are right.

## Errors

| Error | Meaning |
|---|---|
| `IntakeUnavailableError` | The reader could not be reached or was too slow |
| `InvalidIntakeOutputError` | The answer failed validation, or a quote is not in the complaint |

Both are kinds of `IntakeError`. After either one, staff read the complaint themselves.

## It must never

- decide the payment type, amount owed, deadline, approval or payout;
- link a payment or change a case;
- put complaint text in logs or error messages.

A payee can be a full UPI ID, so mask it before it is logged or returned by the API.
