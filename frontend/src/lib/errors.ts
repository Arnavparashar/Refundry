import type { ErrorCode, ErrorResponse, FieldError } from "./types";

/** Any failed request. `code` is null when the reply did not come from the API itself. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: ErrorCode | null;
  readonly requestId: string | null;
  readonly fields: FieldError[];
  readonly retryAfterSeconds: number | null;

  constructor(
    message: string,
    details: {
      status?: number;
      code?: ErrorCode;
      requestId?: string | null;
      fields?: FieldError[];
      retryAfterSeconds?: number | null;
    } = {},
  ) {
    super(message);
    this.name = "ApiError";
    this.status = details.status ?? 0;
    this.code = details.code ?? null;
    this.requestId = details.requestId ?? null;
    this.fields = details.fields ?? [];
    this.retryAfterSeconds = details.retryAfterSeconds ?? null;
  }
}

function isErrorResponse(body: unknown): body is ErrorResponse {
  return (
    typeof body === "object" &&
    body !== null &&
    "error" in body &&
    typeof body.error === "object" &&
    body.error !== null &&
    "code" in body.error &&
    "message" in body.error
  );
}

export function toApiError(body: unknown, response: Response): ApiError {
  const status = response.status;
  if (!isErrorResponse(body)) {
    return new ApiError("The server did not answer as expected. Try again in a moment.", {
      status,
      requestId: response.headers.get("X-Request-ID"),
    });
  }
  const { code, message, request_id, fields } = body.error;
  const wait = Number.parseInt(response.headers.get("Retry-After") ?? "", 10);
  return new ApiError(message, {
    status,
    code,
    requestId: request_id,
    fields,
    retryAfterSeconds: Number.isNaN(wait) ? null : wait,
  });
}

export function hasCode(error: unknown, ...codes: ErrorCode[]): boolean {
  return error instanceof ApiError && error.code !== null && codes.includes(error.code);
}

/** True when sending the same request again could work. */
export function isTransient(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 0 || error.status >= 500);
}
