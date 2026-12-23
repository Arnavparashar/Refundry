import { useState } from "react";
import { CaseRefund } from "@/features/cases/CaseRefund";
import { PaymentTrack } from "@/features/payments/PaymentTrack";
import { complaint, days, payment } from "./sample";

/** The case page's own parts, on an invented payment. */
export function SampleCase() {
  const [day, setDay] = useState<(typeof days)[number]>(days[2]);
  return (
    <section
      aria-labelledby="sample-title"
      className="rounded-lg border border-rule bg-panel p-4 sm:p-6"
    >
      <h2 id="sample-title" className="text-sm text-soft">
        A sample complaint
      </h2>
      <p className="max-w-[60ch] pt-1 text-xl">{complaint}</p>
      <div className="mt-4 border-t border-rule">
        <PaymentTrack payment={payment} />
      </div>
      <fieldset className="flex flex-wrap items-center gap-x-3 gap-y-2 pb-3">
        <legend className="font-medium max-sm:pb-2 sm:float-left sm:mr-3">Suppose today is</legend>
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
      </fieldset>
      <CaseRefund item={{ payment, refund: day.refund }} />
    </section>
  );
}
