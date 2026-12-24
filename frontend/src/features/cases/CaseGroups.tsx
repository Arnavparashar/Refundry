import type { CaseGroup, CaseList } from "@/lib/types";

const groups: { group: CaseGroup | null; count: keyof CaseList["groups"]; name: string }[] = [
  { group: "LATE", count: "late", name: "Past deadline" },
  { group: "ON_TIME", count: "on_time", name: "Within deadline" },
  { group: "NO_PAYMENT", count: "no_payment", name: "No payment linked" },
  { group: "RETURNED", count: "returned", name: "Money returned" },
  { group: null, count: "all", name: "All cases" },
];

interface Props {
  counts: CaseList["groups"] | undefined;
  chosen: CaseGroup | null;
  onChoose: (group: CaseGroup | null) => void;
}

/** What each case needs next, with how many need it. Counts follow the search and status. */
export function CaseGroups({ counts, chosen, onChoose }: Props) {
  return (
    <div
      role="group"
      aria-label="Show"
      className="mb-4 grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-rule bg-rule sm:grid-cols-5"
    >
      {groups.map(({ group, count, name }) => (
        <button
          key={name}
          type="button"
          aria-pressed={group === chosen}
          className="flex min-h-11 items-baseline gap-2 border-b-2 border-transparent bg-panel px-4 py-2 text-left text-soft -outline-offset-2 hover:bg-raised hover:text-ink aria-pressed:border-accent aria-pressed:bg-raised aria-pressed:text-ink max-sm:last:col-span-2 lg:flex-col lg:gap-0 lg:py-2.5"
          onClick={() => {
            onChoose(group);
          }}
        >
          <span
            className={`min-w-5 text-xl font-semibold ${group === "LATE" && counts?.late ? "text-accent" : "text-ink"}`}
          >
            {counts ? counts[count] : "–"}
          </span>{" "}
          <span className="font-medium">{name}</span>
        </button>
      ))}
    </div>
  );
}
