import type { CaseStatus } from "@/lib/types";
import { statusNames } from "./status";

// Each status has its own shape, so it can be told apart without colour.
const marks: Record<CaseStatus, { color: string; shape: string; filled?: string }> = {
  NEW: { color: "text-new", shape: "M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2Z" },
  INVESTIGATING: {
    color: "text-working",
    shape: "M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2Z",
    filled: "M8 2a6 6 0 0 1 0 12Z",
  },
  AWAITING_APPROVAL: { color: "text-working", shape: "M3 2h10L3 14h10Z" },
  APPROVED: { color: "text-done", shape: "M2 8.5 6 12.5 14 3.5" },
  REFUNDED: {
    color: "text-done",
    shape: "M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2Z",
    filled: "M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2Z",
  },
  REJECTED: { color: "text-open", shape: "M3 3l10 10M13 3 3 13" },
  CLOSED: { color: "text-soft", shape: "M2.5 2.5h11v11h-11Z", filled: "M2.5 2.5h11v11h-11Z" },
};

export function StatusMark({ status }: { status: CaseStatus }) {
  const { color, shape, filled } = marks[status];
  return (
    <span className={`flex items-center gap-1.5 whitespace-nowrap ${color}`}>
      <svg viewBox="0 0 16 16" aria-hidden className="size-3.5 shrink-0">
        <path d={shape} fill="none" stroke="currentColor" strokeWidth="2" />
        {filled && <path d={filled} fill="currentColor" />}
      </svg>
      <span className="font-medium">{statusNames[status]}</span>
    </span>
  );
}
