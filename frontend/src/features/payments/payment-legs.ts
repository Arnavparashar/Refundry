import type { PaymentDetail, PaymentEvent, PaymentEventKind } from "@/lib/types";

export type LegState = "done" | "failed" | "missing";

export interface Leg {
  kind: PaymentEventKind;
  state: LegState;
  title: string;
  events: PaymentEvent[];
}

const titles: Record<PaymentEventKind, Record<LegState, string>> = {
  DEBIT: { done: "Debited", failed: "Debit failed", missing: "No debit recorded" },
  CREDIT: { done: "Credited", failed: "Credit failed", missing: "No credit recorded" },
  REVERSAL: { done: "Reversed", failed: "Reversal failed", missing: "No reversal recorded" },
};

/** The three moves a payment can make, always all three, so a missing one is visible. */
export function paymentLegs(payment: Pick<PaymentDetail, "events">): Leg[] {
  return (["DEBIT", "CREDIT", "REVERSAL"] as const).map((kind) => {
    const events = payment.events.filter((event) => event.kind === kind);
    const succeeded = events.some((event) => event.outcome === "SUCCEEDED");
    const state = succeeded ? "done" : events.length > 0 ? "failed" : "missing";
    return { kind, state, title: titles[kind][state], events };
  });
}
