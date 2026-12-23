interface IconProps {
  className?: string;
}

/** A small warning mark. Always sits next to words, so it is hidden from screen readers. */
export function FaultIcon({ className = "" }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" aria-hidden className={`size-3.5 shrink-0 ${className}`}>
      <path d="M8 1.2 15.4 14.4H.6Z" fill="none" stroke="currentColor" strokeWidth="1.5" />
      <path d="M8 5.8v4M8 11.2v1.5" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  );
}

/** Shows sort direction in a column heading. */
export function SortIcon({ direction }: { direction: "ascending" | "descending" | "none" }) {
  if (direction === "none") {
    return (
      <svg viewBox="0 0 8 12" aria-hidden className="h-3 w-2 shrink-0 opacity-60">
        <path d="M1 4.5 4 1.5l3 3M1 7.5l3 3 3-3" fill="none" stroke="currentColor" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 8 12" aria-hidden className="h-3 w-2 shrink-0">
      <path
        d={direction === "ascending" ? "M4 2 7.5 9h-7Z" : "M4 10 .5 3h7Z"}
        fill="currentColor"
      />
    </svg>
  );
}
