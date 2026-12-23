import { cleanReference, isReference, lengthOf, REFERENCE_PROBLEM } from "@/lib/text";
import type { FieldError } from "@/lib/types";

export const newCaseFields = ["customer_name", "complaint", "payment_reference"] as const;

export type NewCaseField = (typeof newCaseFields)[number];
export type NewCaseForm = Record<NewCaseField, string>;
export type NewCaseProblems = Partial<Record<NewCaseField, string>>;

export const MAX_COMPLAINT = 4000;

/** The same limits the server applies, so most mistakes show before anything is sent. */
export function checkNewCase(form: NewCaseForm): NewCaseProblems {
  const problems: NewCaseProblems = {};
  const name = lengthOf(form.customer_name.trim());
  const complaint = lengthOf(form.complaint.trim());
  const reference = cleanReference(form.payment_reference);

  if (name === 0) problems.customer_name = "Enter the customer's name.";
  else if (name < 2) problems.customer_name = "Enter at least 2 characters.";
  else if (name > 120) problems.customer_name = "Enter no more than 120 characters.";

  if (complaint === 0) problems.complaint = "Enter the complaint.";
  else if (complaint < 10) problems.complaint = "Enter at least 10 characters.";
  else if (complaint > MAX_COMPLAINT) {
    const over = complaint - MAX_COMPLAINT;
    problems.complaint = `Enter no more than 4,000 characters. This is ${over} over.`;
  }

  if (reference && !isReference(reference)) problems.payment_reference = REFERENCE_PROBLEM;
  return problems;
}

export function newCaseBody(form: NewCaseForm) {
  return {
    customer_name: form.customer_name.trim(),
    complaint: form.complaint.trim(),
    payment_reference: cleanReference(form.payment_reference) || null,
  };
}

/** Puts the server's messages on the fields they name. */
export function problemsFromServer(fields: FieldError[]): NewCaseProblems {
  const problems: NewCaseProblems = {};
  for (const name of newCaseFields) {
    const found = fields.find(({ field }) => field === name);
    if (found) problems[name] = found.message;
  }
  return problems;
}
