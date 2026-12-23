import { useMutation, useQuery, useQueryClient, type QueryClient } from "@tanstack/react-query";
import { createContext, useContext, useEffect, useRef } from "react";
import { useNavigate } from "react-router";
import { api, send, setCsrfToken } from "@/lib/api";
import { hasCode } from "@/lib/errors";
import type { Session, SessionUser } from "@/lib/types";

const SESSION_KEY = ["session"];

/** Null means signed out. */
export function useSession() {
  return useQuery({
    queryKey: SESSION_KEY,
    staleTime: 5 * 60_000,
    queryFn: async ({ signal }): Promise<Session | null> => {
      try {
        const session = await send(api.GET("/api/v1/auth/me", { signal }));
        setCsrfToken(session.csrf_token);
        return session;
      } catch (error) {
        if (hasCode(error, "NOT_AUTHENTICATED")) return null;
        throw error;
      }
    },
  });
}

/** True once the session has ended, but not while someone is signing out. */
export function hasSessionEnded(client: QueryClient): boolean {
  return client.getQueryData(SESSION_KEY) === null;
}

/** Replaces the session and drops everything the previous user loaded. */
function setSession(client: QueryClient, session: Session | null) {
  setCsrfToken(session?.csrf_token ?? null);
  client.setQueryData(SESSION_KEY, session);
  client.removeQueries({ predicate: (query) => query.queryKey[0] !== SESSION_KEY[0] });
}

/** Runs for every failed request, so an ended session shows the login page from anywhere. */
export function handleSessionError(client: QueryClient, error: unknown) {
  if (hasCode(error, "NOT_AUTHENTICATED")) setSession(client, null);
  if (hasCode(error, "CSRF_FAILED")) void client.invalidateQueries({ queryKey: SESSION_KEY });
}

export function useLogin() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: { username: string; password: string }) =>
      send(api.POST("/api/v1/auth/login", { body })),
    onSuccess: (session) => {
      setSession(client, session);
    },
  });
}

export function useLogout() {
  const navigate = useNavigate();
  return useMutation({
    mutationFn: () => send(api.POST("/api/v1/auth/logout")),
    // The login page clears the session. Clearing it here would make RequireSession redirect
    // first, and the next person to sign in would land on this user's page.
    onSuccess: () => navigate("/login", { state: { signedOut: true } }),
  });
}

/** Forgets the session as soon as the page shows, if it was reached by signing out. */
export function useClearSessionOnArrival(justSignedOut: boolean) {
  const client = useQueryClient();
  const shouldClear = useRef(justSignedOut);
  useEffect(() => {
    if (shouldClear.current) setSession(client, null);
    shouldClear.current = false;
  }, [client]);
}

export const UserContext = createContext<SessionUser | null>(null);

/** The signed-in user. Only for components inside RequireSession. */
export function useUser(): SessionUser {
  const user = useContext(UserContext);
  if (!user) throw new Error("useUser needs a signed-in page around it.");
  return user;
}
