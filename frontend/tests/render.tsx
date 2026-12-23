import { render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter } from "react-router";
import { App } from "@/app/App";
import { createQueryClient } from "@/app/query-client";
import { routes } from "@/app/routes";

/** Opens the whole app at a path, against the mock API. */
export function openApp(path: string, { starting = { retries: 0, delay: 0 } } = {}) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  render(<App client={createQueryClient({ retries: 0, starting })} router={router} />);
  return {
    user: userEvent.setup(),
    router,
    address: () => router.state.location.pathname + router.state.location.search,
  };
}
