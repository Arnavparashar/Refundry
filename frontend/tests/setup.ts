import "@testing-library/jest-dom/vitest";
import { cleanup, configure } from "@testing-library/react";
import { setupServer } from "msw/node";
import { afterAll, afterEach, beforeAll, beforeEach } from "vitest";
import { resetDb } from "./mocks/db";
import { handlers } from "./mocks/handlers";

export const server = setupServer(...handlers);

// The default of one second is too short on a slow computer.
configure({ asyncUtilTimeout: 4_000 });

// jsdom has no layout, so tests always see the wide table.
window.matchMedia = (query) =>
  ({
    matches: false,
    media: query,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }) as unknown as MediaQueryList;
// Nothing scrolls into view either, so the landing page's simulation waits for Play.
window.IntersectionObserver = class {
  observe() {}
  disconnect() {}
} as unknown as typeof IntersectionObserver;
window.scrollTo = () => undefined;

beforeAll(() => {
  server.listen({ onUnhandledFrame: "error" });
});
beforeEach(resetDb);
afterEach(() => {
  cleanup();
  server.resetHandlers();
});
afterAll(() => {
  server.close();
});
