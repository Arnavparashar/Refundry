import { useRef, useState } from "react";
import { Button } from "@/components/Button";
import { useUser } from "@/features/auth/session";
import { PaymentFacts } from "@/features/payments/PaymentFacts";
import { PaymentSearch } from "@/features/payments/PaymentSearch";
import { PaymentTrack } from "@/features/payments/PaymentTrack";
import type { CaseDetail } from "@/lib/types";
import { useLinkPayment } from "./queries";

/** The payment a case holds, and the way to link or replace it. */
export function CasePayment({ item }: { item: CaseDetail }) {
  const user = useUser();
  const link = useLinkPayment(item.id);
  const [isSearching, setIsSearching] = useState(false);
  const [message, setMessage] = useState("");
  const headingRef = useRef<HTMLHeadingElement>(null);
  const { payment, reported_payment_reference: reported } = item;
  const canLink =
    user.role === "STAFF" && (item.status === "NEW" || item.status === "INVESTIGATING");

  function choose(paymentId: string, reference: string) {
    setMessage("");
    link.mutate(paymentId, {
      onSuccess: () => {
        setIsSearching(false);
        setMessage(`Payment ${reference} is now linked to this case.`);
        headingRef.current?.focus();
      },
    });
  }

  return (
    <section
      aria-labelledby="payment"
      className="rounded-lg border border-rule bg-panel px-4 pt-3 pb-4 sm:px-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 border-b border-rule pb-3">
        <h2 id="payment" ref={headingRef} tabIndex={-1} className="font-semibold">
          Payment
        </h2>
        {canLink && (
          <Button
            aria-expanded={isSearching}
            onClick={() => {
              setIsSearching(!isSearching);
              setMessage("");
              link.reset();
            }}
          >
            {isSearching ? "Close search" : payment ? "Replace payment" : "Find a payment"}
          </Button>
        )}
      </div>
      <p role="status" className={message ? "pt-2 font-medium text-done" : ""}>
        {message}
      </p>

      {canLink && isSearching && (
        <PaymentSearch
          caseId={item.id}
          isReplacing={payment !== null}
          linkingId={link.isPending ? link.variables : null}
          error={link.error}
          onChoose={choose}
        />
      )}

      {payment ? (
        <>
          <PaymentTrack payment={payment} />
          <PaymentFacts payment={payment} />
          {reported && reported !== payment.reference && (
            <p className="pt-3 text-soft">
              The customer reported a different reference, {reported}.
            </p>
          )}
        </>
      ) : (
        <div className="max-w-[72ch] py-3">
          <p className="font-medium">No payment linked</p>
          <p className="text-soft">
            {reported
              ? `The customer reported reference ${reported}, which matched no payment when the case was opened.`
              : "The customer gave no payment reference."}
          </p>
        </div>
      )}
    </section>
  );
}
