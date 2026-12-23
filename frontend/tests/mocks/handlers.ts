import { http, HttpResponse } from "msw/http";
import { authHandlers } from "./auth-handlers";
import { caseHandlers } from "./case-handlers";
import { paymentHandlers } from "./payment-handlers";

export const handlers = [
  http.get("/health/live", () => HttpResponse.json({ status: "ok" })),
  ...authHandlers,
  ...caseHandlers,
  ...paymentHandlers,
];
