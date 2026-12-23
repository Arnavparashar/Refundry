/** Counts characters the way the server does, so an emoji is one and not two. */
export function lengthOf(text: string): number {
  return Array.from(text).length;
}

/** Lets a screen reader switch voice for Hindi. */
export function langOf(text: string): "hi" | undefined {
  return /\p{Script=Devanagari}/u.test(text) ? "hi" : undefined;
}

/** Checks a payment reference as typed. Spaces are allowed because people paste them. */
export function cleanReference(text: string): string {
  return text.replace(/\s/g, "");
}

export const REFERENCE_PROBLEM = "Enter the 12-digit payment reference.";

export function isReference(text: string): boolean {
  return /^[0-9]{12}$/.test(text);
}
