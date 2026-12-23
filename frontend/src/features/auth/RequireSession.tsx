import { Outlet } from "react-router";
import { ErrorNotice } from "@/components/ErrorNotice";
import { Loading } from "@/components/Loading";
import { UserContext, useSession } from "./session";

export function RequireSession() {
  const session = useSession();

  if (session.data) {
    return (
      <UserContext value={session.data.user}>
        <Outlet />
      </UserContext>
    );
  }
  return (
    <main className="max-w-xl p-4 sm:p-6">
      {session.isPending ? (
        <Loading>Opening the desk…</Loading>
      ) : (
        <ErrorNotice
          title="The desk could not be opened."
          error={session.error}
          onRetry={() => void session.refetch()}
        />
      )}
    </main>
  );
}
