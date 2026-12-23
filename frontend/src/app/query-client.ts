import { MutationCache, QueryCache, QueryClient } from "@tanstack/react-query";
import { handleSessionError, SESSION_KEY } from "@/features/auth/session";
import { isTransient, isUnanswered } from "@/lib/errors";

/** A sleeping server takes about a minute to start, so the first request keeps trying for longer. */
const STARTING = { retries: 40, delay: 3_000 };

export function createQueryClient({ retries = 2, starting = STARTING } = {}): QueryClient {
  const onError = (error: Error) => {
    handleSessionError(client, error);
  };
  const client: QueryClient = new QueryClient({
    queryCache: new QueryCache({ onError }),
    mutationCache: new MutationCache({ onError }),
    defaultOptions: {
      queries: {
        staleTime: 15_000,
        retry: (failures, error) => failures < retries && isTransient(error),
      },
    },
  });
  client.setQueryDefaults(SESSION_KEY, {
    retry: (failures, error) =>
      failures < (isUnanswered(error) ? starting.retries : retries) && isTransient(error),
    retryDelay: starting.delay,
  });
  return client;
}
