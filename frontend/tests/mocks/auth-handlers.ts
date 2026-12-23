import { http, HttpResponse } from "msw/http";
import type { Session, SessionUser } from "@/lib/types";
import { db, signIn } from "./db";
import { fail } from "./replies";

function sessionReply() {
  if (!db.user) return fail("NOT_AUTHENTICATED", "Your session has ended. Try again.");
  const body: Session = { user: db.user, csrf_token: db.csrfToken };
  return HttpResponse.json(body);
}

export const authHandlers = [
  http.get("/api/v1/auth/me", () => sessionReply()),

  http.post<never, { role: SessionUser["role"] }>("/api/v1/auth/demo", async ({ request }) => {
    const { role } = await request.json();
    signIn(role === "STAFF" ? "asha" : "vikram");
    return sessionReply();
  }),
];
