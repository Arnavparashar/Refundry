import type { PaymentDetail, RefundAnswer } from "@/lib/types";

export const complaint = "Paid ₹2,400 to the shop on Monday, money gone, shop says not received.";

const amount_paise = 240_000;

/** An invented payment to a shop, in the shape the API returns. */
export const payment: PaymentDetail = {
  id: "sample",
  reference: "635512340001",
  amount_paise,
  payment_type: "MERCHANT",
  payer_name: "Rohan Namuna",
  payer_upi_id_masked: "ro***@simbank",
  payee_name: "Example Kirana Store",
  payee_upi_id_masked: "ex***@simbank",
  paid_at: "2026-12-21T05:50:00Z",
  linked_case: null,
  events: [
    {
      id: "debit",
      kind: "DEBIT",
      outcome: "SUCCEEDED",
      amount_paise,
      occurred_at: "2026-12-21T05:50:00Z",
    },
    {
      id: "credit",
      kind: "CREDIT",
      outcome: "FAILED",
      amount_paise,
      occurred_at: "2026-12-21T05:50:30Z",
    },
  ],
};

function answer(calculated_for: string, days_late: number, compensation_paise: number) {
  return {
    outcome: "DUE",
    calculation: {
      refund_paise: amount_paise,
      compensation_paise,
      total_paise: amount_paise + compensation_paise,
      reversal_due_by: "2026-12-26",
      days_allowed: 5,
      days_late,
      compensation_per_day_paise: 10_000,
      calculated_for,
    },
  } satisfies RefundAnswer;
}

/** Fixed answers, not a second copy of the rules. The late ones are examples in docs/RULES.md. */
export const days = [
  { label: "22 Dec", refund: answer("2026-12-22", 0, 0) },
  { label: "27 Dec", refund: answer("2026-12-27", 1, 10_000) },
  { label: "30 Dec", refund: answer("2026-12-30", 4, 40_000) },
] as const;
