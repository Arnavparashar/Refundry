import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { CaseRefund } from "@/features/cases/CaseRefund";
import { Deadline } from "@/features/cases/Deadline";
import type { RefundAnswer } from "@/lib/types";
import { caseDetail, findCase } from "./mocks/db";

function show(refund: RefundAnswer) {
  const { payment } = caseDetail(findCase("Ramesh Kulkarni"));
  if (!payment) throw new Error("This case needs a payment.");
  render(<CaseRefund payment={payment} refund={refund} />);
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

it.each([
  ["DUE", { days_late: 4 }, "4 days late"],
  ["DUE", { days_late: 1 }, "1 day late"],
  ["DUE", { days_late: 0, calculated_for: "2026-12-26" }, "Due today"],
  ["DUE", { days_late: 0, calculated_for: "2026-12-25" }, "1 day left"],
  ["REVERSED", { days_late: 4 }, "Returned 4 days late"],
  ["REVERSED", { days_late: 0 }, "Returned"],
  ["NOT_FAILED", null, "No refund due"],
  ["INCONSISTENT", null, "Check by hand"],
] as const)("sums up a deadline: %s %o", (outcome, change, text) => {
  const calculation = change && { ...late, ...change };
  const { container } = render(<Deadline refund={{ outcome, calculation }} />);
  expect(container).toHaveTextContent(new RegExp(`^${text}$`));
});
