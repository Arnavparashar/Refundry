import type { CaseStatus, PaymentType } from "@/lib/types";

export const statusNames: Record<CaseStatus, string> = {
  NEW: "New",
  INVESTIGATING: "Investigating",
  AWAITING_APPROVAL: "Awaiting approval",
  APPROVED: "Approved",
  REFUNDED: "Refunded",
  REJECTED: "Rejected",
  CLOSED: "Closed",
};

export const paymentTypeNames: Record<PaymentType, string> = {
  PERSON: "Person",
  MERCHANT: "Merchant",
};
