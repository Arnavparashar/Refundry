import { useState } from "react";
import { CaseRefund } from "@/features/cases/CaseRefund";
import { PaymentTrack } from "@/features/payments/PaymentTrack";
import { complaint, days, payment } from "./sample";

/** The case page's own parts, on an invented payment. */
export function SampleCase() {
  const [day, setDay] = useState<(typeof days)[number]>(days[2]);
  return (
    <section aria-labelledby="sample-title" className="border-y border-rule py-6">
      <h2 id="sample-title" className="text-soft">
        A sample complaint
      </h2>
      <p className="pt-1 pb-3 text-xl">{complaint}</p>
      <PaymentTrack payment={payment} />
      <div
        role="radiogroup"
        aria-labelledby="sample-day"
        className="mb-6 grid items-center gap-x-6 gap-y-2 border-t border-rule pt-6 sm:grid-cols-3"
      >
        <p id="sample-day" className="text-lg font-semibold">
          Suppose today is
        </p>
        <div className="flex gap-3 sm:col-span-2">
          {days.map((each) => (
            <label
              key={each.label}
              className="flex h-11 cursor-pointer items-center rounded-sm border border-edge px-3.5 font-medium hover:border-accent has-checked:border-accent has-checked:text-accent has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ink sm:h-9"
            >
              <input
                type="radio"
                name="day"
                className="sr-only"
                checked={each === day}
                onChange={() => {
                  setDay(each);
                }}
              />
              {each.label}
            </label>
          ))}
        </div>
      </div>
      <CaseRefund item={{ payment, refund: day.refund }} isBare />
    </section>
  );
}
