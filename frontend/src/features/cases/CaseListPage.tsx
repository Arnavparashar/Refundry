import type { ReactNode } from "react";
import { Link } from "react-router";
import { Button, buttonStyles } from "@/components/Button";
import { ErrorNotice } from "@/components/ErrorNotice";
import { Loading } from "@/components/Loading";
import { PageHeading } from "@/components/PageHeading";
import { Pagination } from "@/components/Pagination";
import { useUser } from "@/features/auth/session";
import { useIsNarrow } from "@/lib/use-is-narrow";
import { useNow } from "@/lib/use-now";
import { CaseFilters } from "./CaseFilters";
import { CaseGroups } from "./CaseGroups";
import { CaseStack } from "./CaseStack";
import { CaseTable } from "./CaseTable";
import { PAGE_SIZE, useCases } from "./queries";
import { useListParams } from "./use-list-params";

export function CaseListPage() {
  const user = useUser();
  const { params, text, setText, change } = useListParams();
  const cases = useCases(params);
  const now = useNow();
  const isNarrow = useIsNarrow();
  const isFiltered = params.q !== "" || params.group !== null || params.status.length > 0;
  const total = cases.data?.total;
  const canCreate = user.role === "STAFF";

  return (
    <>
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 py-4">
        <PageHeading title="Cases">Cases</PageHeading>
        <CaseFilters
          text={text}
          onText={setText}
          status={params.status}
          onStatus={(status) => {
            change({ status });
          }}
        />
        <p role="status" className="ml-auto text-soft">
          {total !== undefined && `${total} ${total === 1 ? "case" : "cases"}`}
        </p>
      </div>
      <CaseGroups
        counts={cases.data?.groups}
        chosen={params.group}
        onChoose={(group) => {
          change({ group });
        }}
      />

      {cases.isError && (
        <ErrorNotice
          title="The cases could not be loaded."
          error={cases.error}
          onRetry={() => void cases.refetch()}
        />
      )}
      {cases.isPending && <Loading>Loading cases…</Loading>}
      {cases.data && cases.data.items.length > 0 && (
        <div
          aria-busy={cases.isPlaceholderData}
          className={cases.isPlaceholderData ? "opacity-70 transition-opacity" : ""}
        >
          {isNarrow ? (
            <CaseStack cases={cases.data.items} now={now} params={params} onSort={change} />
          ) : (
            <CaseTable cases={cases.data.items} now={now} params={params} onSort={change} />
          )}
          <Pagination
            label="Case pages"
            page={cases.data.page}
            pageSize={PAGE_SIZE}
            total={cases.data.total}
            onChange={(page) => {
              change({ page });
              window.scrollTo(0, 0);
            }}
          />
        </div>
      )}
      {cases.data?.items.length === 0 && (
        <div className="rounded-lg border border-rule bg-panel px-4 py-6">
          {cases.data.total > 0 ? (
            <Empty title="There is nothing on this page.">
              <Button
                onClick={() => {
                  change({ page: 1 });
                }}
              >
                Go to page 1
              </Button>
            </Empty>
          ) : isFiltered ? (
            <Empty title="No cases match this search.">
              <Button
                onClick={() => {
                  change({ q: "", group: null, status: [] });
                }}
              >
                Clear search and filters
              </Button>
            </Empty>
          ) : (
            <Empty title="There are no cases yet.">
              {canCreate && (
                <Link to="/cases/new" className={buttonStyles.quiet}>
                  Open the first case
                </Link>
              )}
            </Empty>
          )}
        </div>
      )}
    </>
  );
}

function Empty({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="space-y-3">
      <p>{title}</p>
      {children}
    </div>
  );
}
