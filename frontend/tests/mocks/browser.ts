import { setupWorker } from "msw/browser";
import { db, restoreDb } from "./db";
import { handlers } from "./handlers";

const SAVED = "refundry-mock";

/** Answers API calls in the browser. A reload keeps this tab's changes; a new tab starts fresh. */
export async function startMocks() {
  const saved = sessionStorage.getItem(SAVED);
  if (saved) restoreDb(saved);
  const worker = setupWorker(...handlers);
  worker.events.on("response:mocked", () => {
    sessionStorage.setItem(SAVED, JSON.stringify(db));
  });
  await worker.start({ onUnhandledFrame: "bypass", quiet: true });
}
