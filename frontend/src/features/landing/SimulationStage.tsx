import type { CSSProperties, ReactNode } from "react";
import { formatPaise } from "@/lib/money";
import { days, payment } from "./sample";
import { shownFrom, type steps } from "./steps";

const calendar = [21, 22, 23, 24, 25, 26, 27, 28, 29, 30];
const DUE = 26;
const DAY_SECONDS = 0.32;
const owed = days[2].refund.calculation.total_paise;

/** A picture of the step. The words beside it say the same, so screen readers skip this. */
export function SimulationStage({ index, step }: { index: number; step: (typeof steps)[number] }) {
  const [from, to] = step.money;
  const isStuck = index > 0 && !step.isPlanned;
  const showsDays = index >= shownFrom.days;
  const isCounting = index === shownFrom.days;
  return (
    <div aria-hidden className="pt-4">
      <div className="relative h-11">
        <span className="absolute inset-x-0 top-1/2 border-t-2 border-dashed border-edge" />
        <span
          className={`sim-money absolute top-0 flex h-11 items-center rounded-sm border-2 px-3 text-lg font-semibold ${
            step.isPlanned
              ? "border-dashed border-edge bg-panel text-soft"
              : isStuck
                ? "border-open bg-open-wash text-open"
                : "border-accent bg-accent text-on-accent"
          }`}
          style={{ "--from": from, "--to": to } as CSSProperties}
        >
          {formatPaise(step.isPlanned ? owed : payment.amount_paise)}
        </span>
      </div>
      <div className="grid grid-cols-3 pt-2 font-medium">
        <span>Rohan</span>
        <span className="text-center text-soft">Between banks</span>
        <span className="text-right">The shop</span>
      </div>

      <div className="pt-7">
        <ol className="grid grid-cols-10 gap-1">
          {calendar.map((day, each) => (
            <li key={day} className="rounded-xs bg-raised">
              <span
                className={`block rounded-xs py-1.5 text-center text-sm font-semibold ${dayLook(day, showsDays)} ${isCounting ? "sim-appear" : ""}`}
                style={{ animationDelay: `${String(each * DAY_SECONDS)}s` }}
              >
                {day}
              </span>
            </li>
          ))}
        </ol>
        <div className="grid grid-cols-10 gap-1 pt-1.5 text-sm">
          <span className="col-span-6 text-soft">December, 5 days allowed</span>
          {showsDays && (
            <span
              className={`col-span-4 text-accent ${isCounting ? "sim-appear" : ""}`}
              style={{ animationDelay: `${String(calendar.length * DAY_SECONDS)}s` }}
            >
              4 days late
            </span>
          )}
        </div>
      </div>

      <div className="mt-6 grid min-h-17 grid-cols-3 gap-x-4 border-t border-rule pt-4">
        <Found label="Complaint" from={shownFrom.case} index={index}>
          Case opened
        </Found>
        <Found label="Payment" from={shownFrom.payment} index={index}>
          Never credited
        </Found>
        <Found label="Total owed" from={shownFrom.amount} index={index}>
          <span className="text-xl text-accent">{formatPaise(owed)}</span>
        </Found>
      </div>
    </div>
  );
}

function Found(props: { label: string; from: number; index: number; children: ReactNode }) {
  const { label, from, index, children } = props;
  return (
    <div>
      <p className="text-sm text-soft">{label}</p>
      {index >= from && (
        <p className={`font-semibold ${index === from ? "sim-appear" : ""}`}>{children}</p>
      )}
    </div>
  );
}

function dayLook(day: number, hasPassed: boolean): string {
  if (!hasPassed && day > 21) return "bg-raised text-soft";
  return day > DUE ? "bg-accent text-on-accent" : "bg-soft text-on-accent";
}
