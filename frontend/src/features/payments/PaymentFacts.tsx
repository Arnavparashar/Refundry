import type { ReactNode } from "react";
import { formatPaise } from "@/lib/money";
import { formatDateTime } from "@/lib/time";
import type { PaymentDetail } from "@/lib/types";

export function PaymentFacts({ payment }: { payment: PaymentDetail }) {
  return (
    <dl className="grid grid-cols-2 gap-x-6 gap-y-3 border-t border-rule pt-3 sm:grid-cols-3">
      <Fact label="Amount">{formatPaise(payment.amount_paise)}</Fact>
      <Fact label="Paid">
        <time dateTime={payment.paid_at}>{formatDateTime(payment.paid_at)}</time>
      </Fact>
      <Fact label="Payment reference">{payment.reference}</Fact>
      <Fact label="Payer" detail={payment.payer_upi_id_masked}>
        {payment.payer_name}
      </Fact>
      <Fact label="Payee" detail={payment.payee_upi_id_masked}>
        {payment.payee_name}
      </Fact>
      <Fact label="Payment type">
        {payment.payment_type === "PERSON" ? "To a person" : "To a merchant"}
      </Fact>
    </dl>
  );
}

function Fact({
  label,
  detail,
  children,
}: {
  label: string;
  detail?: string;
  children: ReactNode;
}) {
  return (
    <div className="min-w-0 wrap-anywhere">
      <dt className="text-sm text-soft">{label}</dt>
      <dd className="font-medium">{children}</dd>
      {detail && <dd className="text-sm text-soft">{detail}</dd>}
    </div>
  );
}
