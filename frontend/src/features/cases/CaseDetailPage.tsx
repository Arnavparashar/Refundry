import { Link, useParams } from "react-router";
import { ErrorNotice } from "@/components/ErrorNotice";
import { Loading } from "@/components/Loading";
import { MessagePage } from "@/components/MessagePage";
import { hasCode } from "@/lib/errors";
import { langOf } from "@/lib/text";
import type { CaseDetail } from "@/lib/types";
import { CaseHeader } from "./CaseHeader";
import { CaseHistory } from "./CaseHistory";
import { CasePayment } from "./CasePayment";
import { CaseRefund } from "./CaseRefund";
import { NotBuiltYet } from "./NotBuiltYet";
import { useCase } from "./queries";

export function CaseDetailPage() {
  const { caseId = "" } = useParams();
  const query = useCase(caseId);

  // An address whose ID is not even an ID is refused as invalid, which means the same to staff.
  if (hasCode(query.error, "CASE_NOT_FOUND", "VALIDATION_FAILED")) {
    return (
      <MessagePage title="Case not found">
        <p>No case has this address. Check the link, or search for the case reference.</p>
        <p>
          <Link to="/cases" className="link">
            Go to all cases
          </Link>
        </p>
      </MessagePage>
    );
  }
  if (query.data) {
    return (
      <>
        {query.isError && (
          <div className="pt-3">
            <ErrorNotice
              title="This case could not be refreshed. It may have changed."
              error={query.error}
              onRetry={() => void query.refetch()}
            />
          </div>
        )}
        <CaseView key={query.data.id} item={query.data} />
      </>
    );
  }
  if (query.isError) {
    return (
      <div className="max-w-xl py-6">
        <ErrorNotice
          title="This case could not be loaded."
          error={query.error}
          onRetry={() => void query.refetch()}
        />
      </div>
    );
  }
  return <Loading>Loading the case…</Loading>;
}

function CaseView({ item }: { item: CaseDetail }) {
  return (
    <article>
      <CaseHeader item={item} />
      <div className="grid gap-x-10 gap-y-7 lg:grid-cols-[minmax(0,1fr)_19rem]">
        <div className="min-w-0 space-y-6">
          {item.payment && item.refund && (
            <CaseRefund payment={item.payment} refund={item.refund} />
          )}
          <section aria-labelledby="complaint">
            <h2 id="complaint" className="font-semibold">
              Complaint
            </h2>
            <p
              lang={langOf(item.complaint)}
              className="mt-1 max-w-[72ch] text-lg wrap-anywhere whitespace-pre-wrap"
            >
              {item.complaint}
            </p>
          </section>
          <CasePayment item={item} />
        </div>
        <div className="min-w-0 space-y-7">
          <CaseHistory caseId={item.id} />
          <NotBuiltYet />
        </div>
      </div>
    </article>
  );
}
