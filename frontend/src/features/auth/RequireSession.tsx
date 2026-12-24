import { Outlet } from "react-router";
import { ErrorNotice } from "@/components/ErrorNotice";
import { BeforeDesk, Opening } from "./Opening";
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
    <BeforeDesk>
      {session.isPending ? (
        <Opening />
      ) : (
        <div className="max-w-xl py-6">
          <ErrorNotice
            title="The desk could not be opened."
            error={session.error}
            onRetry={() => void session.refetch()}
          />
        </div>
      )}
    </BeforeDesk>
  );
}
