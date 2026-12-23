import type { CaseDetail, PaymentDetail, RefundAnswer, SessionUser } from "@/lib/types";
import { seed, users, type Data, type StoredCase } from "./seed";

interface State extends Data {
  user: SessionUser | null;
  csrfToken: string;
  /** Times of failed logins, by username. */
  failures: Record<string, number[]>;
}

function fresh(): State {
  return { ...seed(Date.now()), user: null, csrfToken: "", failures: {} };
}

/** The mock server's memory. Handlers change it, so later requests see the change. */
export let db: State = fresh();

export function resetDb() {
  db = fresh();
}

export function signIn(name: keyof typeof users) {
  db.user = users[name];
  db.csrfToken = crypto.randomUUID();
}

export function holderOf(paymentId: string) {
  const holder = db.cases.find((item) => item.paymentId === paymentId);
  return holder ? { id: holder.id, reference: holder.reference } : null;
}

export function paymentDetail(paymentId: string): PaymentDetail | null {
  const payment = db.payments.find(({ id }) => id === paymentId);
  return payment ? { ...payment, linked_case: holderOf(paymentId) } : null;
}

export function caseDetail({ paymentId, ...rest }: StoredCase): CaseDetail {
  const payment = paymentId ? paymentDetail(paymentId) : null;
  return { ...rest, payment, refund: payment && refundOf(payment) };
}

/** A fixed answer in the right shape. The real rules are tested in the backend. */
function refundOf({ amount_paise }: PaymentDetail): RefundAnswer {
  return {
    outcome: "DUE",
    calculation: {
      refund_paise: amount_paise,
      compensation_paise: 0,
      total_paise: amount_paise,
      reversal_due_by: "2026-12-26",
      days_allowed: 5,
      days_late: 0,
      compensation_per_day_paise: 10_000,
      calculated_for: "2026-12-23",
    },
  };
}

export function findCase(text: string): StoredCase {
  const found = db.cases.find(
    (item) => item.customer_name === text || item.reference === text || item.id === text,
  );
  if (!found) throw new Error(`No mock case for ${text}.`);
  return found;
}
