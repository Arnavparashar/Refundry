import type { NewCaseForm } from "./new-case-form";

let draft: { userId: string; form: NewCaseForm } | null = null;

/** Keeps an unfinished case in memory while its author signs in again. */
export function keepDraft(userId: string, form: NewCaseForm) {
  draft = { userId, form };
}

/** Only the person who wrote a draft gets it back. */
export function draftOf(userId: string): NewCaseForm | null {
  return draft?.userId === userId ? draft.form : null;
}

export function dropDraft() {
  draft = null;
}
