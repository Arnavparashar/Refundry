import { Link, NavLink, Outlet, ScrollRestoration } from "react-router";
import { Brand } from "@/components/Brand";
import { ErrorNotice } from "@/components/ErrorNotice";
import { SimulatedNotice } from "@/components/SimulatedNotice";
import { useSwitchRole, useUser } from "@/features/auth/session";

const roles = [
  ["STAFF", "Staff"],
  ["APPROVER", "Approver"],
] as const;

const navLink =
  "flex h-11 items-center border-b-3 border-transparent pt-0.75 font-medium text-soft hover:text-ink aria-[current=page]:border-accent aria-[current=page]:text-ink";

export function Layout() {
  const user = useUser();
  const switchRole = useSwitchRole();
  return (
    <div className="flex min-h-dvh flex-col">
      <a
        href="#main"
        className="sr-only z-10 bg-accent px-3 py-2 font-medium text-on-accent focus:not-sr-only focus:absolute focus:top-1 focus:left-1"
      >
        Skip to content
      </a>
      <SimulatedNotice className="max-w-360 px-4 sm:px-6" />
      <header className="border-b border-rule bg-panel">
        <div className="mx-auto flex w-full max-w-360 flex-wrap items-center gap-x-6 px-4 sm:px-6">
          <Link to="/">
            <Brand className="text-lg" />
          </Link>
          <nav aria-label="Main" className="flex gap-5">
            <NavLink to="/cases" end className={navLink}>
              Cases
            </NavLink>
            {user.role === "STAFF" && (
              <NavLink to="/cases/new" className={navLink}>
                New case
              </NavLink>
            )}
          </nav>
          <div className="ml-auto flex items-center gap-4 max-sm:w-full max-sm:justify-between max-sm:border-t max-sm:border-rule">
            <p className="text-soft">{user.display_name}</p>
            <div role="group" aria-label="View as" className="flex gap-1">
              {roles.map(([role, name]) => (
                <button
                  key={role}
                  type="button"
                  aria-pressed={role === user.role}
                  disabled={switchRole.isPending}
                  className="h-11 rounded-sm border border-transparent px-3 font-medium text-soft hover:text-ink aria-pressed:border-accent aria-pressed:text-accent sm:h-8"
                  onClick={() => {
                    if (role !== user.role) switchRole.mutate(role);
                  }}
                >
                  {name}
                </button>
              ))}
            </div>
          </div>
        </div>
      </header>
      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-360 flex-1 px-4 pb-10 sm:px-6">
        {switchRole.error && (
          <div className="pt-3">
            <ErrorNotice title="The role was not switched." error={switchRole.error} />
          </div>
        )}
        <Outlet />
      </main>
      <ScrollRestoration />
    </div>
  );
}
