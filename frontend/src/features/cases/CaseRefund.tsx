import type { ReactNode } from "react";
import { formatPaise } from "@/lib/money";
import { formatDay } from "@/lib/time";
import type { CaseDetail, RefundCalculation } from "@/lib/types";
import { DeadlineLine } from "./DeadlineLine";

type Item = Pick<CaseDetail, "payment" | "refund">;

/**
 * What the linked payment is owed. The server works it out; no amount is calculated here.
 * Its three columns match the payment timeline. `isBare` leaves out the box around it.
 */
export function CaseRefund({ item, isBare = false }: { item: Item; isBare?: boolean }) {
  return (
    <section
      aria-labelledby="refund"
      className={isBare ? "" : "rounded-lg border border-rule bg-raised px-4 py-4 sm:px-5"}
    >
      <h2 id="refund" className="sr-only">
        Refund
      </h2>
      <Answer item={item} />
    </section>
  );
}

function Answer({ item: { payment, refund } }: { item: Item }) {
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
    <div className="grid gap-x-6 gap-y-5 sm:grid-cols-3">
      <div className="min-w-0">
        <dl>
          <Figure label={isReversed ? "Refund" : "Total owed"} isLarge>
            {isReversed ? "Already returned" : formatPaise(calculation.total_paise)}
          </Figure>
        </dl>
        <p className="pt-1">
          {isReversed ? `The payment was reversed on ${day}.` : `If refunded today, ${day}.`}
        </p>
      </div>
      <div className="min-w-0 sm:col-span-2 sm:pt-1.5">
        <DeadlineLine calculation={calculation} paidAt={payment.paid_at} isReversed={isReversed} />
        <dl className="grid grid-cols-2 gap-x-6 gap-y-3 pt-3 lg:grid-cols-4">
          {!isReversed && <Figure label="Refund">{formatPaise(calculation.refund_paise)}</Figure>}
          <Figure label="Compensation">{formatPaise(calculation.compensation_paise)}</Figure>
          <Figure label="Reversal due by">{formatDay(calculation.reversal_due_by)}</Figure>
          <Figure label="Days late" isLate={calculation.days_late > 0}>
            {calculation.days_late}
          </Figure>
        </dl>
        <p className="pt-3 text-sm text-soft">
          {ruleText(calculation, payment.payment_type === "PERSON")}
          {isReversed &&
            calculation.compensation_paise > 0 &&
            " The payment record does not say whether the compensation was paid."}
        </p>
      </div>
    </div>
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

interface FigureProps {
  label: string;
  isLarge?: boolean;
  isLate?: boolean;
  children: ReactNode;
}

function Figure({ label, isLarge, isLate, children }: FigureProps) {
  return (
    <div>
      <dt className="text-sm text-soft">{label}</dt>
      <dd
        className={
          isLarge
            ? "text-3xl font-semibold tracking-tight"
            : `font-medium ${isLate ? "text-accent" : ""}`
        }
      >
        {children}
      </dd>
    </div>
  );
}
