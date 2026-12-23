import type { CaseStatus } from "@/lib/types";
import { StatusMark } from "./StatusMark";
import { statusNames } from "./status";

// The only statuses a case can have until approval and refunds are built.
const reachable: CaseStatus[] = ["NEW", "INVESTIGATING"];

interface Props {
  text: string;
  onText: (text: string) => void;
  status: CaseStatus[];
  onStatus: (status: CaseStatus[]) => void;
}

export function CaseFilters({ text, onText, status, onStatus }: Props) {
  // A link may already filter by another status, so that one is offered too.
  const offered = [...reachable, ...status.filter((each) => !reachable.includes(each))];
  return (
    <search className="flex flex-wrap items-center gap-x-5 gap-y-2.5 max-sm:w-full">
      <label className="flex items-center gap-2 max-sm:w-full">
        <span className="sr-only">Search cases by reference, customer or payment reference</span>
        <input
          type="search"
          className="control w-full sm:w-84"
          placeholder="Case, customer or payment reference"
          maxLength={120}
          value={text}
          onChange={(event) => {
            onText(event.target.value);
          }}
        />
      </label>
      <fieldset className="flex flex-wrap items-center gap-x-2">
        <legend className="sr-only">Status</legend>
        {offered.map((each) => (
          <label
            key={each}
            className="flex h-11 cursor-pointer items-center gap-2 rounded-sm border border-rule px-2.5 hover:border-edge has-checked:border-edge has-checked:bg-raised sm:h-9"
          >
            <input
              type="checkbox"
              className="size-4 accent-accent"
              aria-label={statusNames[each]}
              checked={status.includes(each)}
              onChange={(event) => {
                onStatus(
                  event.target.checked
                    ? [...status, each]
                    : status.filter((other) => other !== each),
                );
              }}
            />
            <StatusMark status={each} />
          </label>
        ))}
      </fieldset>
    </search>
  );
}
