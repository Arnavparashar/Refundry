const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;

// en-US gives "Sep" where en-IN gives "Sept". The parts are put in Indian order below.
const parts = new Intl.DateTimeFormat("en-US", {
  timeZone: "Asia/Kolkata",
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "numeric",
  minute: "2-digit",
  hour12: true,
});

function read(iso: string) {
  const found = new Map(parts.formatToParts(new Date(iso)).map((part) => [part.type, part.value]));
  return (type: Intl.DateTimeFormatPartTypes) => found.get(type) ?? "";
}

/** "21 Dec 2026, 6:42 pm", in India whatever the computer's own time zone is. */
export function formatDateTime(iso: string): string {
  const get = read(iso);
  const time = `${get("hour")}:${get("minute")} ${get("dayPeriod").toLowerCase()}`;
  return `${formatDate(iso)}, ${time}`;
}

/** "21 Dec 2026" */
export function formatDate(iso: string): string {
  const get = read(iso);
  return `${get("day")} ${get("month")} ${get("year")}`;
}

/** "26 Dec 2026", from a calendar date in India such as "2026-12-26". */
export function formatDay(day: string): string {
  return formatDate(`${day}T00:00:00+05:30`);
}

/** Whole days from one calendar date to another. */
export function daysBetween(from: string, to: string): number {
  return (Date.parse(to) - Date.parse(from)) / DAY;
}

function count(value: number, unit: string): string {
  return `${value} ${unit}${value === 1 ? "" : "s"}`;
}

/** The largest whole unit: "4 days", "5 hours", "12 min". */
export function formatDuration(ms: number): string {
  if (ms >= DAY) return count(Math.floor(ms / DAY), "day");
  if (ms >= HOUR) return count(Math.floor(ms / HOUR), "hour");
  if (ms >= MINUTE) return `${Math.floor(ms / MINUTE)} min`;
  return "under 1 min";
}

export function elapsed(fromIso: string, toIso: string): number {
  return Date.parse(toIso) - Date.parse(fromIso);
}

/** How long a case has been open. A clock running slightly behind the server counts as zero. */
export function caseAge(createdAt: string, now: number): string {
  return formatDuration(Math.max(0, now - Date.parse(createdAt)));
}
