import { http, HttpResponse } from "msw/http";
import type { Session } from "@/lib/types";
import { db, signIn } from "./db";
import { fail, invalid, refuseSignedOut } from "./replies";
import { users } from "./seed";

export const MOCK_PASSWORD = "demo";
const WINDOW = 15 * 60_000;
const MAX_FAILURES = 5;

function sessionReply() {
  if (!db.user) return fail("NOT_AUTHENTICATED", "Sign in to continue.");
  const body: Session = { user: db.user, csrf_token: db.csrfToken };
  return HttpResponse.json(body);
}

function isMockUser(name: string): name is keyof typeof users {
  return Object.hasOwn(users, name);
}

export const authHandlers = [
  http.get("/api/v1/auth/me", () => sessionReply()),

  http.post<never, { username?: string; password?: string }>(
    "/api/v1/auth/login",
    async ({ request }) => {
      const { username = "", password = "" } = await request.json();
      const name = username.trim();
      const blank = [
        ...(name ? [] : [{ field: "username", message: "This is required." }]),
        ...(password ? [] : [{ field: "password", message: "This is required." }]),
      ];
      if (blank.length > 0) return invalid(blank);

      const now = Date.now();
      const recent = (db.failures[name] ?? []).filter((time) => now - time < WINDOW);
      const [oldest] = recent;
      if (oldest !== undefined && recent.length >= MAX_FAILURES) {
        const wait = Math.ceil((oldest + WINDOW - now) / 1000);
        return fail(
          "TOO_MANY_ATTEMPTS",
          "Too many failed sign-ins. Wait a few minutes and try again.",
          {
            headers: { "Retry-After": String(wait) },
          },
        );
      }
      if (!isMockUser(name) || password !== MOCK_PASSWORD) {
        db.failures[name] = [...recent, now];
        return fail("INVALID_CREDENTIALS", "The username or password is not correct.");
      }
      db.failures[name] = [];
      signIn(name);
      return sessionReply();
    },
  ),

  http.post("/api/v1/auth/logout", ({ request }) => {
    const refusal = refuseSignedOut();
    if (refusal) return refusal;
    if (request.headers.get("X-CSRF-Token") !== db.csrfToken) {
      return fail(
        "CSRF_FAILED",
        "This request could not be verified. Reload the page and try again.",
      );
    }
    db.user = null;
    return new HttpResponse(null, { status: 204 });
  }),
];
