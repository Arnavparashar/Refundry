import { daysBetween } from "@/lib/time";
import type { RefundAnswer } from "@/lib/types";

const days = (count: number) => `${count} ${count === 1 ? "day" : "days"}`;

/** Where a case stands against its deadline, in a few words. */
export function Deadline({ refund }: { refund: RefundAnswer | null }) {
  if (!refund) return <span className="text-soft">No payment linked</span>;
  const { outcome, calculation } = refund;
  if (outcome === "NOT_FAILED") return <span className="text-soft">No refund due</span>;
  if (!calculation) return <span className="font-medium">Check by hand</span>;
  const late = calculation.days_late;
  if (outcome === "REVERSED") {
    return <span className="text-soft">Returned{late > 0 && ` ${days(late)} late`}</span>;
  }
  if (late > 0) return <span className="font-medium text-accent">{days(late)} late</span>;
  const left = daysBetween(calculation.calculated_for, calculation.reversal_due_by);
  return left === 0 ? "Due today" : `${days(left)} left`;
}

/** What is owed today, for a payment that has not reversed. */
export function owedToday(refund: RefundAnswer | null): number | null {
  return refund?.outcome === "DUE" ? (refund.calculation?.total_paise ?? null) : null;
}
