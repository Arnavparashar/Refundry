import type { FieldError } from "@/lib/types";
import { parseRupees } from "@/lib/money";
import { cleanReference, isReference, REFERENCE_PROBLEM } from "@/lib/text";

export interface SearchForm {
  reference: string;
  amount: string;
  date: string;
}

export interface PaymentCriteria {
  reference?: string;
  amount_paise?: number;
  date?: string;
}

type Problems = Partial<Record<keyof SearchForm, string>>;

/** Turns what was typed into a search, or says what is wrong with it. */
export function readSearchForm(form: SearchForm): {
  criteria: PaymentCriteria;
  problems: Problems;
} {
  const criteria: PaymentCriteria = {};
  const problems: Problems = {};
  const reference = cleanReference(form.reference);
  if (reference) {
    if (isReference(reference)) criteria.reference = reference;
    else problems.reference = REFERENCE_PROBLEM;
  }
  if (form.amount.trim()) {
    const paise = parseRupees(form.amount);
    if (paise === null) problems.amount = "Enter rupees, such as 2,400 or 2400.50.";
    else if (paise === 0) problems.amount = "Enter an amount above zero.";
    else criteria.amount_paise = paise;
  }
  if (form.date) {
    if (form.date >= "2000-01-01" && form.date <= "2100-01-01") criteria.date = form.date;
    else problems.date = "Enter a date from 2000 onwards.";
  }
  return { criteria, problems };
}

/** The server names the amount field after its paise. */
export function serverProblems(fields: FieldError[]): Problems {
  const problems: Problems = {};
  for (const { field, message } of fields) {
    if (field === "amount_paise") problems.amount = message;
    if (field === "reference" || field === "date") problems[field] = message;
  }
  return problems;
}
