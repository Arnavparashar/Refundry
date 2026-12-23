import { Navigate, Outlet, useLocation } from "react-router";
import { ErrorNotice } from "@/components/ErrorNotice";
import { Loading } from "@/components/Loading";
import { UserContext, useSession } from "./session";

export function RequireSession() {
  const session = useSession();
  const location = useLocation();

  if (session.data) {
    return (
      <UserContext value={session.data.user}>
        <Outlet />
      </UserContext>
    );
  }
  if (session.isPending) {
    return (
      <main className="px-4 sm:px-6">
        <Loading>Checking your sign-in…</Loading>
      </main>
    );
  }
  if (session.isError) {
    return (
      <main className="max-w-xl p-4 sm:p-6">
        <ErrorNotice
          title="Your sign-in could not be checked."
          error={session.error}
          onRetry={() => void session.refetch()}
        />
      </main>
    );
  }
  const wanted = location.pathname + location.search + location.hash;
  return <Navigate to={`/login?next=${encodeURIComponent(wanted)}`} replace />;
}
