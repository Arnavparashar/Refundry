import { Link } from "react-router";
import { Button } from "@/components/Button";
import { Pagination } from "@/components/Pagination";
import type { components } from "@/lib/api-types";
import { formatPaise } from "@/lib/money";
import { formatDateTime } from "@/lib/time";

interface Props {
  list: components["schemas"]["PaymentList"];
  isStale: boolean;
  caseId: string;
  isReplacing: boolean;
  linkingId: string | null;
  onChoose: (paymentId: string, reference: string) => void;
  onPage: (page: number) => void;
}

export function PaymentResults({
  list,
  isStale,
  caseId,
  isReplacing,
  linkingId,
  onChoose,
  onPage,
}: Props) {
  const verb = isReplacing ? "Use instead" : "Link";
  return (
    <div aria-busy={isStale} className={isStale ? "opacity-70" : ""}>
      <p role="status" className="pb-2 font-medium">
        {list.total === 0
          ? "No payment matches. Check the details, or search by one of them alone."
          : `${list.total} ${list.total === 1 ? "payment matches" : "payments match"}`}
      </p>
      <ul>
        {list.items.map((payment) => (
          <li
            key={payment.id}
            className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-t border-rule py-2"
          >
            <div className="min-w-0 wrap-anywhere">
              <p>
                <span className="font-medium">{formatPaise(payment.amount_paise)}</span>
                <span className="ml-4">{payment.reference}</span>
                <span className="ml-4 text-soft">{formatDateTime(payment.paid_at)}</span>
              </p>
              <p className="text-sm text-soft">
                {payment.payer_name} ({payment.payer_upi_id_masked}) to {payment.payee_name} (
                {payment.payee_upi_id_masked})
              </p>
            </div>
            {!payment.linked_case ? (
              <Button
                disabled={linkingId !== null}
                onClick={() => {
                  onChoose(payment.id, payment.reference);
                }}
              >
                {linkingId === payment.id ? "Linking…" : verb}{" "}
                <span className="sr-only">payment {payment.reference}</span>
              </Button>
            ) : payment.linked_case.id === caseId ? (
              <p className="text-soft">Linked to this case</p>
            ) : (
              <p className="text-soft">
                Held by{" "}
                <Link to={`/cases/${payment.linked_case.id}`} className="link">
                  {payment.linked_case.reference}
                </Link>
              </p>
            )}
          </li>
        ))}
      </ul>
      <Pagination
        label="Payment pages"
        page={list.page}
        pageSize={list.page_size}
        total={list.total}
        onChange={onPage}
      />
    </div>
  );
}
