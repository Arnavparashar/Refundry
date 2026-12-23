import { Link, useLocation } from "react-router";
import { formatPaise } from "@/lib/money";
import { caseAge } from "@/lib/time";
import type { CaseSort, CaseSummary, SortOrder } from "@/lib/types";
import type { ListParams } from "./list-params";
import { paymentTypeNames } from "./status";
import { StatusMark } from "./StatusMark";

const choices: { sort: CaseSort; order: SortOrder; label: string }[] = [
  { sort: "created_at", order: "desc", label: "Newest first" },
  { sort: "created_at", order: "asc", label: "Oldest first" },
  { sort: "reference", order: "asc", label: "Case, low to high" },
  { sort: "reference", order: "desc", label: "Case, high to low" },
  { sort: "customer_name", order: "asc", label: "Customer, A to Z" },
  { sort: "customer_name", order: "desc", label: "Customer, Z to A" },
  { sort: "status", order: "asc", label: "Status, earliest stage first" },
  { sort: "status", order: "desc", label: "Status, latest stage first" },
];

interface Props {
  cases: CaseSummary[];
  now: number;
  params: ListParams;
  onSort: (change: Pick<ListParams, "sort" | "order">) => void;
}

/** The case list on a phone or a narrow window. */
export function CaseStack({ cases, now, params, onSort }: Props) {
  const { search } = useLocation();
  return (
    <>
      <label className="flex items-center gap-2 pb-3 text-soft">
        Sort
        <select
          className="control flex-1 text-ink"
          value={choices.findIndex(
            (choice) => choice.sort === params.sort && choice.order === params.order,
          )}
          onChange={(event) => {
            const choice = choices[Number(event.target.value)];
            if (choice) onSort({ sort: choice.sort, order: choice.order });
          }}
        >
          {choices.map((choice, index) => (
            <option key={choice.label} value={index}>
              {choice.label}
            </option>
          ))}
        </select>
      </label>
      <ul className="overflow-hidden rounded-lg border border-rule bg-panel">
        {cases.map((item) => (
          <li
            key={item.id}
            className="relative grid grid-cols-[1fr_auto] gap-x-3 gap-y-0.5 border-b border-rule px-3.5 py-3 last:border-b-0"
          >
            <span className="min-w-0 truncate font-medium">{item.customer_name}</span>
            {item.payment ? (
              <span className="text-right font-medium">
                {formatPaise(item.payment.amount_paise)}
              </span>
            ) : (
              <span className="text-right text-soft">No payment linked</span>
            )}
            <span>
              <Link
                to={`/cases/${item.id}`}
                state={{ list: search }}
                className="text-soft underline underline-offset-3 after:absolute after:inset-0"
              >
                {item.reference}
              </Link>
            </span>
            <span className="text-right text-soft">
              {item.payment && paymentTypeNames[item.payment.payment_type]}
            </span>
            <StatusMark status={item.status} />
            <span className="text-right text-soft">
              {caseAge(item.created_at, now)}, {item.assignee?.display_name ?? "unassigned"}
            </span>
          </li>
        ))}
      </ul>
    </>
  );
}
