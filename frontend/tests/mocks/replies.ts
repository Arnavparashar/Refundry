import { HttpResponse } from "msw/http";
import type { ErrorCode, ErrorResponse, FieldError } from "@/lib/types";
import { db } from "./db";

const status: Record<ErrorCode, number> = {
  NOT_AUTHENTICATED: 401,
  INVALID_CREDENTIALS: 401,
  FORBIDDEN: 403,
  CSRF_FAILED: 403,
  CASE_NOT_FOUND: 404,
  PAYMENT_NOT_FOUND: 404,
  NOT_FOUND: 404,
  METHOD_NOT_ALLOWED: 405,
  INVALID_TRANSITION: 409,
  PAYMENT_ALREADY_LINKED: 409,
  VALIDATION_FAILED: 422,
  TOO_MANY_ATTEMPTS: 429,
  TOO_MANY_REQUESTS: 429,
  INTERNAL_ERROR: 500,
  NOT_READY: 503,
};

/** An error in the contract's one shape. */
export function fail(
  code: ErrorCode,
  message: string,
  { fields = [], headers = {} }: { fields?: FieldError[]; headers?: Record<string, string> } = {},
) {
  const request_id = crypto.randomUUID();
  const body: ErrorResponse = { error: { code, message, request_id, fields } };
  return HttpResponse.json(body, {
    status: status[code],
    headers: { ...headers, "X-Request-ID": request_id },
  });
}

export function invalid(fields: FieldError[], message = "Some details are missing or not valid.") {
  return fail("VALIDATION_FAILED", message, { fields });
}

export function refuseSignedOut() {
  return db.user ? null : fail("NOT_AUTHENTICATED", "Your session has ended. Try again.");
}

/** The checks before any change to a case: signed in, CSRF token, then staff. */
export function refuseChange(request: Request) {
  const signedOut = refuseSignedOut();
  if (signedOut) return signedOut;
  if (request.headers.get("X-CSRF-Token") !== db.csrfToken) {
    return fail(
      "CSRF_FAILED",
      "This request could not be verified. Reload the page and try again.",
    );
  }
  if (db.user?.role !== "STAFF") return fail("FORBIDDEN", "Only staff can do this.");
  return null;
}
