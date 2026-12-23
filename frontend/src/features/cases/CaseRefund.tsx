import type { ReactNode } from "react";
import { formatPaise } from "@/lib/money";
import { formatDay } from "@/lib/time";
import type { CaseDetail, RefundCalculation } from "@/lib/types";

/** What the linked payment is owed. The server works it out; nothing is calculated here. */
export function CaseRefund({ item }: { item: CaseDetail }) {
  return (
    <section aria-labelledby="refund">
      <h2 id="refund" className="border-b border-rule pb-1.5 font-semibold">
        Refund
      </h2>
      <div className="pt-3">
        <Answer item={item} />
      </div>
    </section>
  );
}

function Answer({ item: { payment, refund } }: { item: CaseDetail }) {
  if (!payment || !refund) {
    return <Message title="Nothing to work out yet">Link the payment first.</Message>;
  }
  const { calculation, outcome } = refund;
  if (outcome === "NOT_FAILED") {
    return (
      <Message title="No refund is due">
        The record does not show a failed payment: either the customer was not charged, or the
        receiver was paid.
      </Message>
    );
  }
  if (!calculation) {
    return (
      <Message title="Check this payment by hand">
        Its record contradicts itself, so no amount has been worked out.
      </Message>
    );
  }
  const isReversed = outcome === "REVERSED";
  const day = formatDay(calculation.calculated_for);
  return (
    <>
      <p className="max-w-[72ch]">
        {isReversed ? `The payment was reversed on ${day}.` : `If refunded today, ${day}.`}{" "}
        <span className="text-soft">
          {ruleText(calculation, payment.payment_type === "PERSON")}
        </span>
      </p>
      <dl className="grid grid-cols-2 gap-x-6 gap-y-3 pt-3 sm:grid-cols-3">
        <Figure label="Refund">
          {isReversed ? "Already returned" : formatPaise(calculation.refund_paise)}
        </Figure>
        <Figure label="Compensation">{formatPaise(calculation.compensation_paise)}</Figure>
        {!isReversed && <Figure label="Total">{formatPaise(calculation.total_paise)}</Figure>}
        <Figure label="Reversal due by">{formatDay(calculation.reversal_due_by)}</Figure>
        <Figure label="Days late">{calculation.days_late}</Figure>
      </dl>
      {isReversed && calculation.compensation_paise > 0 && (
        <p className="pt-3 text-soft">
          The payment record does not say whether the compensation was paid.
        </p>
      )}
    </>
  );
}

function ruleText(calculation: RefundCalculation, isToPerson: boolean): string {
  const { days_allowed: days, compensation_per_day_paise: rate } = calculation;
  return (
    `A payment to a ${isToPerson ? "person" : "merchant"} must be reversed within ` +
    `${days} ${days === 1 ? "day" : "days"}. After that, ${formatPaise(rate)} is owed for each day.`
  );
}

function Message({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="max-w-[72ch]">
      <p className="font-medium">{title}</p>
      <p className="text-soft">{children}</p>
    </div>
  );
}

function Figure({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-sm text-soft">{label}</dt>
      <dd className="font-medium">{children}</dd>
    </div>
  );
}
