/** `className` gives it the width of the page below, so their edges line up. */
export function SimulatedNotice({ className }: { className: string }) {
  return (
    <aside aria-label="About this data" className="bg-raised text-xs text-soft">
      <p className={`mx-auto w-full py-0.5 ${className}`}>
        Simulated data. No real payments, people or banks.
      </p>
    </aside>
  );
}
