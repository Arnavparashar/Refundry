import { QueryClientProvider, type QueryClient } from "@tanstack/react-query";
import { RouterProvider, type RouterProviderProps } from "react-router";

interface Props {
  client: QueryClient;
  router: RouterProviderProps["router"];
}

export function App({ client, router }: Props) {
  return (
    <QueryClientProvider client={client}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  );
}
