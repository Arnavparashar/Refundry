# Evals

**Not built yet.** There are no test complaints, scripts or results here.

## What will be measured

How often each fact is misread, separately for Hindi, English and Hinglish:

- amount
- payment date
- payee
- payment reference

A wrong value and a missed value are counted separately, because a wrong value can mislead staff.
A value given when the complaint has none counts as wrong.

Complaint reading and a keyword baseline will run on the same cases, and both results will be
reported.

## Test complaints

- Written separately from the keyword rules and prompts, so neither is tuned to its own test.
- Labelled as simulated. No real customer complaints.
- Expected answers are written down before anything is run.
- Some have missing facts, more than one payment, or instructions hidden in the text.
