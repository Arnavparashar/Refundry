import { formatPaise } from "@/lib/money";
import { elapsed, formatDateTime, formatDuration } from "@/lib/time";
import type { PaymentDetail, PaymentEvent } from "@/lib/types";
import { paymentLegs, type Leg, type LegState } from "./payment-legs";

/**
 * Where the money went, as three stops. A solid line reaches a stop the money reached.
 * A dashed line leads to a stop with nothing recorded.
 */
export function PaymentTrack({ payment }: { payment: PaymentDetail }) {
  const legs = paymentLegs(payment);
  const arrived = legs.some((leg) => leg.kind !== "DEBIT" && leg.state === "done");
  const debit = payment.events.find(
    (event) => event.kind === "DEBIT" && event.outcome === "SUCCEEDED",
  );
  const owner = {
    DEBIT: `From ${payment.payer_name}`,
    CREDIT: `To ${payment.payee_name}`,
    REVERSAL: `Back to ${payment.payer_name}`,
  };
  return (
    <ol aria-label="Payment timeline" className="grid gap-x-6 pt-4 pb-5 sm:grid-cols-3">
      {legs.map((leg, index) => (
        <li
          key={leg.kind}
          className={`relative pb-5 pl-8 last:pb-0 sm:pt-7 sm:pb-0 sm:pl-0 ${toneOf(leg, arrived)}`}
        >
          <Rail next={legs[index + 1]} arrived={arrived} />
          <Stop state={leg.state} />
          <h3 className="text-lg font-semibold">{leg.title}</h3>
          <div className="text-ink">
            <p className="text-soft wrap-anywhere">{owner[leg.kind]}</p>
            {leg.events.map((event) => (
              <EventLine key={event.id} event={event} debit={debit} />
            ))}
          </div>
        </li>
      ))}
    </ol>
  );
}

/** Missing and failed stops stand out only while the money has reached nobody. */
function toneOf(leg: Leg, arrived: boolean): string {
  if (leg.state === "done") return leg.kind === "DEBIT" ? "text-ink" : "text-done";
  return arrived ? "text-soft" : "text-open";
}

/** The line on to the next stop: down the side on phones, across the top on wider screens. */
function Rail({ next, arrived }: { next: Leg | undefined; arrived: boolean }) {
  if (!next) return null;
  const line = next.state === "done" ? "border-solid" : "border-dashed";
  return (
    <span
      aria-hidden
      className={`absolute top-7 bottom-0.5 left-[0.5625rem] border-l-2 border-current sm:top-[0.5625rem] sm:-right-4.5 sm:bottom-auto sm:left-6.5 sm:border-t-2 sm:border-l-0 ${line} ${toneOf(next, arrived)}`}
    />
  );
}

function Stop({ state }: { state: LegState }) {
  return (
    <svg viewBox="0 0 20 20" aria-hidden className="absolute top-0.5 left-0 size-5 sm:top-0">
      {state === "done" ? (
        <>
          <circle cx="10" cy="10" r="9" fill="currentColor" />
          <path d="m5.5 10.5 3 3 6-6.5" fill="none" className="stroke-page" strokeWidth="2" />
        </>
      ) : (
        <>
          <circle
            cx="10"
            cy="10"
            r="8.5"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeDasharray={state === "missing" ? "3.2 2.5" : undefined}
          />
          {state === "failed" && (
            <path d="m6.5 6.5 7 7m0-7-7 7" stroke="currentColor" strokeWidth="2" />
          )}
        </>
      )}
    </svg>
  );
}

function EventLine({ event, debit }: { event: PaymentEvent; debit: PaymentEvent | undefined }) {
  const failed = event.outcome === "FAILED";
  return (
    <div className="mt-1">
      <p>
        <span className="font-medium">{formatPaise(event.amount_paise)}</span>
        {failed && " attempted, failed"}
      </p>
      <p className="text-sm text-soft">
        <time dateTime={event.occurred_at}>{formatDateTime(event.occurred_at)}</time>
        {debit && event.kind !== "DEBIT" && (
          <span className="block">
            {formatDuration(elapsed(debit.occurred_at, event.occurred_at))} after the debit
          </span>
        )}
      </p>
    </div>
  );
}
