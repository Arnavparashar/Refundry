import type { ReactNode } from "react";
import { formatPaise } from "@/lib/money";

interface Claim {
  title: string;
  text: string;
  attempt: ReactNode;
  /** Who gives the answer, or sees it. */
  source: string;
  answer: ReactNode;
  detail: string;
}

/** The answers are the app's own words for each situation, or the database's. */
const claims: Claim[] = [
  {
    title: "The amount is never a guess",
    text: "Fixed rules work it out from the payment record, or say that they cannot.",
    attempt: (
      <>
        {formatPaise(240_000)} left the customer’s account, but the record says{" "}
        {formatPaise(200_000)} came back.
      </>
    ),
    source: "Staff see",
    answer: "Check this payment by hand",
    detail: "Its record contradicts itself, so no amount has been worked out.",
  },
  {
    title: "The history cannot be rewritten",
    text: "Every step is saved with who did it and when.",
    attempt: "The app itself tries to delete a step from a case’s history.",
    source: "The database answers",
    answer: "permission denied for table case_events",
    detail: "The app may only add to the history and read it.",
  },
  {
    title: "One payment, one case",
    text: "So the same refund is never worked on twice.",
    attempt: "Asha and Meera link the same payment to two cases at the same moment. Asha is first.",
    source: "Meera sees",
    answer: (
      <>
        That payment is already linked to case <span className="whitespace-nowrap">RF-000022.</span>
      </>
    ),
    detail: "The other case is left as it was.",
  },
];

/** Each promise beside a situation that tests it, on the page's three columns. */
export function Proof() {
  return (
    <ul className="mt-6 border-b border-rule">
      {claims.map(({ title, text, attempt, source, answer, detail }) => (
        <li
          key={title}
          className="grid items-start gap-x-6 gap-y-4 border-t border-rule py-7 md:grid-cols-3"
        >
          <div className="md:pr-6">
            <h3 className="text-xl font-semibold">{title}</h3>
            <p className="pt-1 text-lg text-soft">{text}</p>
          </div>
          <p className="text-lg md:pt-0.5 md:pr-6">{attempt}</p>
          <div className="rounded-lg border border-rule bg-panel px-5 py-4">
            <p className="text-sm text-soft">{source}</p>
            <p className="pt-1 text-lg font-semibold">{answer}</p>
            <p className="pt-1 text-soft">{detail}</p>
          </div>
        </li>
      ))}
    </ul>
  );
}
