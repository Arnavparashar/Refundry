import { isMockMode } from "@/lib/mock-mode";

export function SimulatedNotice() {
  return (
    <aside
      aria-label="About this data"
      className="flex flex-wrap items-center gap-x-3 bg-band px-4 py-0.5 text-xs text-soft sm:px-6"
    >
      {isMockMode && (
        <strong className="rounded-sm border border-dashed border-ink px-1.5 leading-4 font-semibold text-ink">
          Mock data
        </strong>
      )}
      <p>Simulated data. No real payments, people or banks.</p>
    </aside>
  );
}
