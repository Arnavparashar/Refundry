const RUPEES = /^₹?\s*(\d+|\d{1,3}(?:,\d{2,3})*,\d{3})(?:\.(\d{1,2}))?$/;

/** 12500000 becomes "₹1,25,000.00". Works on integer paise only. */
export function formatPaise(paise: number): string {
  if (!Number.isSafeInteger(paise)) throw new RangeError("Paise must be a whole number.");
  const digits = Math.abs(paise).toString().padStart(3, "0");
  const rupees = BigInt(digits.slice(0, -2)).toLocaleString("en-IN");
  return `${paise < 0 ? "−" : ""}₹${rupees}.${digits.slice(-2)}`;
}

/** Reads rupees as typed, such as "2,400" or "₹1,25,000.5". Null if it is not an exact amount. */
export function parseRupees(text: string): number | null {
  const match = RUPEES.exec(text.trim());
  if (!match) return null;
  const [, rupees = "", fraction = ""] = match;
  const paise = BigInt(rupees.replaceAll(",", "") + fraction.padEnd(2, "0"));
  return paise <= BigInt(Number.MAX_SAFE_INTEGER) ? Number(paise) : null;
}
