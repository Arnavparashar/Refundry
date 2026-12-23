import { Link, useLocation } from "react-router";
import { SortIcon } from "@/components/icons";
import { formatPaise } from "@/lib/money";
import { caseAge, formatDateTime } from "@/lib/time";
import type { CaseSort, CaseSummary } from "@/lib/types";
import type { ListParams } from "./list-params";
import { paymentTypeNames } from "./status";
import { StatusMark } from "./StatusMark";

interface Props {
  cases: CaseSummary[];
  now: number;
  params: ListParams;
  onSort: (change: Pick<ListParams, "sort" | "order">) => void;
}

const cell = "border-b border-rule px-3 py-2 first:pl-4 last:pr-4";

export function CaseTable({ cases, now, params, onSort }: Props) {
  const heading = { params, onSort };
  const { search } = useLocation();
  return (
    <table className="w-full border-separate border-spacing-0 overflow-hidden rounded-lg border border-rule bg-panel text-left">
      <caption className="sr-only">Cases</caption>
      <thead>
        <tr className="[&>th]:border-b [&>th]:border-rule [&>th]:bg-raised">
          <SortHeading {...heading} sort="reference" label="Case" />
          <SortHeading {...heading} sort="customer_name" label="Customer" />
          <th scope="col" className="px-3 text-right font-medium text-soft">
            Amount
          </th>
          <th scope="col" className="px-3 font-medium text-soft">
            Paid to
          </th>
          <SortHeading {...heading} sort="status" label="Status" />
          <SortHeading {...heading} sort="created_at" label="Age" />
          <th scope="col" className="px-3 font-medium text-soft">
            Opened
          </th>
          <th scope="col" className="px-3 font-medium text-soft last:pr-4">
            Assignee
          </th>
        </tr>
      </thead>
      <tbody>
        {cases.map((item) => (
          <tr key={item.id} className="group relative last:[&>*]:border-b-0 hover:bg-raised">
            <th scope="row" className={`${cell} font-normal whitespace-nowrap`}>
              {/* The link covers the row, so a click anywhere opens the case. */}
              <Link
                to={`/cases/${item.id}`}
                state={{ list: search }}
                className="font-medium underline-offset-3 group-hover:text-accent group-hover:underline after:absolute after:inset-0"
              >
                {item.reference}
              </Link>
            </th>
            <td className={`${cell} max-w-64 truncate`}>{item.customer_name}</td>
            {item.payment ? (
              <>
                <td className={`${cell} text-right font-medium whitespace-nowrap`}>
                  {formatPaise(item.payment.amount_paise)}
                </td>
                <td className={cell}>{paymentTypeNames[item.payment.payment_type]}</td>
              </>
            ) : (
              <>
                <td className={cell} />
                <td className={`${cell} whitespace-nowrap text-soft`}>No payment linked</td>
              </>
            )}
            <td className={cell}>
              <StatusMark status={item.status} />
            </td>
            <td className={`${cell} whitespace-nowrap`}>{caseAge(item.created_at, now)}</td>
            <td className={`${cell} whitespace-nowrap text-soft`}>
              <time dateTime={item.created_at}>{formatDateTime(item.created_at)}</time>
            </td>
            <td className={`${cell} whitespace-nowrap`}>
              {item.assignee?.display_name ?? <span className="text-soft">Unassigned</span>}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

interface SortHeadingProps extends Pick<Props, "params" | "onSort"> {
  sort: CaseSort;
  label: string;
}

function SortHeading({ params, onSort, sort, label }: SortHeadingProps) {
  const isActive = params.sort === sort;
  // Age runs the other way to the opening time: the newest case has the smallest age.
  const isAscending = (params.order === "asc") !== (sort === "created_at");
  const direction = !isActive ? "none" : isAscending ? "ascending" : "descending";
  return (
    <th
      scope="col"
      aria-sort={isActive ? direction : undefined}
      className="px-3 font-medium first:pl-4"
    >
      <button
        type="button"
        className={`flex h-9 items-center gap-1.5 hover:text-accent ${isActive ? "text-ink" : "text-soft"}`}
        onClick={() => {
          const first = sort === "created_at" ? "desc" : "asc";
          const other = params.order === "asc" ? "desc" : "asc";
          onSort({ sort, order: isActive ? other : first });
        }}
      >
        {label}
        <SortIcon direction={direction} />
      </button>
    </th>
  );
}
