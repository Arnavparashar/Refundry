import createClient from "openapi-fetch";
import type { paths } from "./api-types";
import { ApiError, toApiError } from "./errors";

let csrfToken: string | null = null;

/** The session query calls this whenever the server hands out a session. */
export function setCsrfToken(token: string) {
  csrfToken = token;
}

export const api = createClient<paths>({
  baseUrl: window.location.origin,
  fetch: (request) => globalThis.fetch(request),
});

api.use({
  onRequest({ request }) {
    if (request.method === "POST" && csrfToken) {
      request.headers.set("X-CSRF-Token", csrfToken);
    }
    return request;
  },
});

/** The demo's server sleeps when nobody is using it. Any request wakes it. */
export function wakeServer() {
  globalThis.fetch("/health/live").catch(() => undefined);
}

/** Turns an openapi-fetch result into data, or throws an ApiError. */
export async function send<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  let result;
  try {
    result = await call;
  } catch (cause) {
    if (cause instanceof DOMException && cause.name === "AbortError") throw cause;
    throw new ApiError("The server could not be reached. Check your connection and try again.");
  }
  if (!result.response.ok) throw toApiError(result.error, result.response);
  return result.data as T;
}
