import { useMutation, useQuery, useQueryClient, type QueryClient } from "@tanstack/react-query";
import { createContext, useContext } from "react";
import { api, send, setCsrfToken } from "@/lib/api";
import { ApiError, hasCode } from "@/lib/errors";
import type { Session, SessionUser } from "@/lib/types";

export const SESSION_KEY = ["session"];
type Role = SessionUser["role"];

async function currentSession(signal: AbortSignal): Promise<Session | null> {
  try {
    return await send(api.GET("/api/v1/auth/me", { signal }));
  } catch (error) {
    if (hasCode(error, "NOT_AUTHENTICATED")) return null;
    throw error;
  }
}

function enterDemo(role: Role) {
  return send(api.POST("/api/v1/auth/demo", { body: { role } }));
}

/** The visitor's session. One is started if there is none, in the role they last had. */
export function useSession() {
  const client = useQueryClient();
  return useQuery({
    queryKey: SESSION_KEY,
    staleTime: 5 * 60_000,
    queryFn: async ({ signal }): Promise<Session> => {
      let session = await currentSession(signal);
      if (!session) {
        await enterDemo(client.getQueryData<Session>(SESSION_KEY)?.user.role ?? "STAFF");
        // Asked again, because a browser that refuses the cookie would start sessions for ever.
        session = await currentSession(signal);
      }
      if (!session)
        throw new ApiError("Your browser is blocking cookies. Allow them for this site.", {
          status: 401,
        });
      setCsrfToken(session.csrf_token);
      return session;
    },
  });
}

/** Runs for every failed request. Renews an ended session, then reloads what it stopped. */
export function handleSessionError(client: QueryClient, error: unknown) {
  if (hasCode(error, "CSRF_FAILED")) void client.invalidateQueries({ queryKey: SESSION_KEY });
  if (!hasCode(error, "NOT_AUTHENTICATED")) return;
  client
    .refetchQueries({ queryKey: SESSION_KEY }, { cancelRefetch: false, throwOnError: true })
    .then(() =>
      client.refetchQueries({
        predicate: ({ state }) => hasCode(state.error, "NOT_AUTHENTICATED"),
      }),
    )
    .catch(() => undefined); // The page already shows why its own request failed.
}

export function useSwitchRole() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: enterDemo,
    onSuccess: (session) => {
      setCsrfToken(session.csrf_token);
      client.setQueryData(SESSION_KEY, session);
      return client.resetQueries({ predicate: ({ queryKey }) => queryKey[0] !== SESSION_KEY[0] });
    },
  });
}

export const UserContext = createContext<SessionUser | null>(null);

/** The current user. Only for components inside RequireSession. */
export function useUser(): SessionUser {
  const user = useContext(UserContext);
  if (!user) throw new Error("useUser needs a page with a session around it.");
  return user;
}
