import type { CaseDetail, PaymentDetail, SessionUser } from "@/lib/types";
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

export function restoreDb(saved: string) {
  db = JSON.parse(saved) as State;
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
  return { ...rest, payment: paymentId ? paymentDetail(paymentId) : null };
}

export function findCase(text: string): StoredCase {
  const found = db.cases.find(
    (item) => item.customer_name === text || item.reference === text || item.id === text,
  );
  if (!found) throw new Error(`No mock case for ${text}.`);
  return found;
}
