import { MutationCache, QueryCache, QueryClient } from "@tanstack/react-query";
import { handleSessionError } from "@/features/auth/session";
import { isTransient } from "@/lib/errors";

export function createQueryClient({ retries = 2 } = {}): QueryClient {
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
  return client;
}
