import { ErrorNotice } from "@/components/ErrorNotice";
import { Loading } from "@/components/Loading";
import { formatDateTime } from "@/lib/time";
import type { CaseEvent } from "@/lib/types";
import { useCaseEvents } from "./queries";

export function CaseHistory({ caseId }: { caseId: string }) {
  const events = useCaseEvents(caseId);
  return (
    <section aria-labelledby="history">
      <h2 id="history" className="border-b border-rule pb-1 font-semibold">
        History
      </h2>
      {events.isPending && <Loading>Loading history…</Loading>}
      {events.isError && (
        <div className="mt-2">
          <ErrorNotice
            title="The history could not be loaded."
            error={events.error}
            onRetry={() => void events.refetch()}
          />
        </div>
      )}
      {events.data?.items.length === 0 && <p className="py-2 text-soft">Nothing recorded yet.</p>}
      <ol>
        {events.data?.items.map((event) => (
          <li key={event.id} className="border-b border-rule py-2">
            <p>
              <span className="font-medium">{event.actor.display_name}</span> {describe(event)}
            </p>
            <time dateTime={event.occurred_at} className="text-sm text-soft">
              {formatDateTime(event.occurred_at)}
            </time>
          </li>
        ))}
      </ol>
    </section>
  );
}

function describe(event: CaseEvent): string {
  switch (event.kind) {
    case "CASE_CREATED": {
      const reported = event.details.reported_payment_reference;
      return reported
        ? `opened the case with reported reference ${reported}.`
        : "opened the case with no payment reference.";
    }
    case "INVESTIGATION_STARTED":
      return "started investigating.";
    case "PAYMENT_LINKED": {
      const { payment_reference, previous_payment_reference } = event.details;
      return previous_payment_reference
        ? `replaced payment ${previous_payment_reference} with ${payment_reference}.`
        : `linked payment ${payment_reference}.`;
    }
  }
}
