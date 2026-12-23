import { daysBetween, formatDate, formatDay } from "@/lib/time";
import type { RefundCalculation } from "@/lib/types";

/** The days since payment against the days allowed. The same facts are given in words beside it. */
export function DeadlineLine({
  calculation,
  paidAt,
  isReversed,
}: {
  calculation: RefundCalculation;
  paidAt: string;
  isReversed: boolean;
}) {
  const { days_allowed: allowed, days_late: late, reversal_due_by: due } = calculation;
  const left = Math.max(0, daysBetween(calculation.calculated_for, due));
  const end = isReversed ? "Reversed" : "Today";
  return (
    <div aria-hidden className="text-sm text-soft">
      <div className="flex h-2.5 gap-0.75">
        <Stretch days={allowed - left} className="bg-soft" />
        <Stretch days={left} className="border border-edge" />
        <Stretch days={late} className="bg-accent" />
      </div>
      <div className="flex justify-between gap-4 pt-1.5">
        <span>Paid {formatDate(paidAt)}</span>
        <span className={late > 0 ? "text-accent" : ""}>
          {late > 0 || left === 0
            ? `${end}, ${formatDay(calculation.calculated_for)}`
            : `${left} ${left === 1 ? "day" : "days"} ${isReversed ? "early" : "left"}`}
        </span>
      </div>
    </div>
  );
}

function Stretch({ days, className }: { days: number; className: string }) {
  if (days === 0) return null;
  return <span className={`rounded-xs ${className}`} style={{ flexGrow: days, flexBasis: 0 }} />;
}
