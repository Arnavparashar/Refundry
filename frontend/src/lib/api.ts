import createClient from "openapi-fetch";
import type { paths } from "./api-types";
import { ApiError, toApiError } from "./errors";

let csrfToken: string | null = null;

/** The session query calls this whenever the server hands out a session. */
export function setCsrfToken(token: string | null) {
  csrfToken = token;
}

export const api = createClient<paths>({
  baseUrl: window.location.origin,
  fetch: (request) => globalThis.fetch(request),
});

api.use({
  onRequest({ request, schemaPath }) {
    if (request.method === "POST" && schemaPath !== "/api/v1/auth/login" && csrfToken) {
      request.headers.set("X-CSRF-Token", csrfToken);
    }
    return request;
  },
});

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
