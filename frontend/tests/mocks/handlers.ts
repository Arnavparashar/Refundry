import { authHandlers } from "./auth-handlers";
import { caseHandlers } from "./case-handlers";
import { paymentHandlers } from "./payment-handlers";

export const handlers = [...authHandlers, ...caseHandlers, ...paymentHandlers];
