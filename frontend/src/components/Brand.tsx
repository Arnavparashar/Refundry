/** The name beside a mark of money turning back. */
export function Brand({ className = "" }: { className?: string }) {
  return (
    <span className={`flex items-center gap-2 font-bold ${className}`}>
      <svg viewBox="0 0 16 16" aria-hidden className="size-[1.35em] shrink-0">
        <rect width="16" height="16" rx="4" className="fill-accent" />
        <path
          d="M11.5 5.25h-5.75a2.6 2.6 0 0 0 0 5.2h3.4M7.2 2.9 4.8 5.25l2.4 2.35"
          fill="none"
          className="stroke-on-accent"
          strokeWidth="1.6"
        />
      </svg>
      Refundry
    </span>
  );
}
