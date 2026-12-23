import { useRef } from "react";
import { Link, useLocation } from "react-router";
import { Button } from "@/components/Button";
import { ErrorNotice } from "@/components/ErrorNotice";
import { PageHeading } from "@/components/PageHeading";
import { useUser } from "@/features/auth/session";
import { caseAge, formatDateTime } from "@/lib/time";
import type { CaseDetail } from "@/lib/types";
import { useNow } from "@/lib/use-now";
import { useStartCase } from "./queries";
import { StatusMark } from "./StatusMark";

export function CaseHeader({ item }: { item: CaseDetail }) {
  const user = useUser();
  const start = useStartCase(item.id);
  const now = useNow();
  const from = useLocation().state as { list?: string } | null;
  const headerRef = useRef<HTMLElement>(null);
  const canStart = user.role === "STAFF" && item.status === "NEW";
  return (
    <header ref={headerRef} className="border-b border-ink pt-3 pb-3">
      <Link to={{ pathname: "/cases", search: from?.list ?? "" }} className="link text-sm">
        All cases
      </Link>
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
        <div className="min-w-0">
          <PageHeading
            title={`${item.reference} ${item.customer_name}`}
            className="mt-0.5 text-2xl wrap-anywhere"
          >
            {item.reference} <span className="font-normal">{item.customer_name}</span>
          </PageHeading>
          <dl className="mt-1 flex flex-wrap gap-x-6 gap-y-0.5 [&_dt]:text-soft [&>div]:flex [&>div]:gap-1.5">
            <div>
              <dt className="sr-only">Status</dt>
              <dd role="status">
                <StatusMark status={item.status} />
              </dd>
            </div>
            <div>
              <dt>Assignee</dt>
              <dd>{item.assignee?.display_name ?? "Unassigned"}</dd>
            </div>
            <div>
              <dt>Open for</dt>
              <dd>{caseAge(item.created_at, now)}</dd>
            </div>
            <div>
              <dt>Opened</dt>
              <dd>
                <time dateTime={item.created_at}>{formatDateTime(item.created_at)}</time> by{" "}
                {item.created_by.display_name}
              </dd>
            </div>
          </dl>
        </div>
        {canStart && (
          <Button
            look="primary"
            className="max-sm:w-full"
            disabled={start.isPending}
            onClick={() => {
              start.mutate(undefined, {
                // The button goes away, so keyboard focus needs somewhere to go.
                onSuccess: () => headerRef.current?.querySelector("h1")?.focus(),
              });
            }}
          >
            {start.isPending ? "Starting…" : "Start investigating"}
          </Button>
        )}
      </div>
      {start.error && (
        <div className="mt-3">
          <ErrorNotice title="The case was not started." error={start.error} />
        </div>
      )}
    </header>
  );
}
