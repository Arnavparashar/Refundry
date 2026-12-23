# Refund rules

Works out the refund, the date a reversal was due and the compensation, using the rules and worked
examples in [docs/RULES.md](../../../../../docs/RULES.md).

- `engine.py` is the calculation. It is pure: no database, no clock, no AI. Money is integer paise.
- `service.py` reads the facts from a payment record and turns UTC times into India dates.

If a payment did not fail, or its record contradicts itself, there is no amount. Staff are told to
check it by hand.
