import { useEffect, useState } from "react";
import { Outlet } from "react-router";
import { ErrorNotice } from "@/components/ErrorNotice";
import { Loading } from "@/components/Loading";
import { UserContext, useSession } from "./session";

const SLOW_MS = 3_000;

function Opening() {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => {
      setSlow(true);
    }, SLOW_MS);
    return () => {
      clearTimeout(timer);
    };
  }, []);
  return (
    <Loading>
      {slow
        ? "Starting the demo. It sleeps when nobody is using it, so this can take about a minute."
        : "Opening the desk…"}
    </Loading>
  );
}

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
        <Opening />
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
