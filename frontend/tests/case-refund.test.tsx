import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { CaseRefund } from "@/features/cases/CaseRefund";
import type { CaseDetail } from "@/lib/types";
import { caseDetail, findCase } from "./mocks/db";

function show(refund: CaseDetail["refund"], payment?: null) {
  const item = caseDetail(findCase("Ramesh Kulkarni"));
  render(<CaseRefund item={{ ...item, ...(payment === null && { payment }), refund }} />);
}

/** The value shown under a label. */
function figure(label: string) {
  return screen.getByText(label, { selector: "dt" }).nextElementSibling;
}

const late = {
  refund_paise: 240_000,
  compensation_paise: 40_000,
  total_paise: 280_000,
  reversal_due_by: "2026-12-26",
  days_allowed: 5,
  days_late: 4,
  compensation_per_day_paise: 10_000,
  calculated_for: "2026-12-30",
};

it("shows what is owed if the refund is made today", () => {
  show({ outcome: "DUE", calculation: late });
  expect(screen.getByText(/If refunded today, 30 Dec 2026/)).toBeVisible();
  expect(figure("Refund")).toHaveTextContent("₹2,400.00");
  expect(figure("Compensation")).toHaveTextContent("₹400.00");
  expect(figure("Total owed")).toHaveTextContent("₹2,800.00");
  expect(figure("Reversal due by")).toHaveTextContent("26 Dec 2026");
  expect(figure("Days late")).toHaveTextContent("4");
});

it("owes only compensation once the payment has reversed", () => {
  show({ outcome: "REVERSED", calculation: { ...late, refund_paise: 0, total_paise: 40_000 } });
  expect(screen.getByText(/reversed on 30 Dec 2026/)).toBeVisible();
  expect(figure("Refund")).toHaveTextContent("Already returned");
  expect(figure("Compensation")).toHaveTextContent("₹400.00");
  expect(screen.getByText(/does not say whether the compensation was paid/)).toBeVisible();
});

it.each([
  ["NOT_FAILED", "No refund is due"],
  ["INCONSISTENT", "Check this payment by hand"],
] as const)("shows no amount when the outcome is %s", (outcome, title) => {
  show({ outcome, calculation: null });
  expect(screen.getByText(title)).toBeVisible();
  expect(screen.queryByText(/₹/)).not.toBeInTheDocument();
});

it("asks for a payment before anything can be worked out", () => {
  show(null, null);
  expect(screen.getByText("Link the payment first.")).toBeVisible();
});
