const steps = [
  { title: "Open a case", text: "Write down the complaint", isBuilt: true },
  { title: "Find the payment", text: "See where the money stopped", isBuilt: true },
  { title: "Work out what is owed", text: "Refund, deadline, compensation", isBuilt: true },
  { title: "Approve it", text: "By a second person", isBuilt: false },
  { title: "Pay it", text: "Once, and only once", isBuilt: false },
];

/** A case's path from complaint to payout. The line is dashed where the app is not built yet. */
export function Progress() {
  return (
    <ol className="grid pt-8 lg:grid-cols-5">
      {steps.map(({ title, text, isBuilt }, index) => {
        const line = `absolute border-edge max-lg:top-5 max-lg:-bottom-1 max-lg:left-1.75 max-lg:border-l-2 lg:top-1.75 lg:right-0 lg:left-4 lg:border-t-2 ${
          steps[index + 1]?.isBuilt ? "" : "border-dashed"
        }`;
        return (
          <li key={title} className="relative pb-7 max-lg:pl-8 lg:pt-7 lg:pr-6 lg:pb-0">
            <span
              aria-hidden
              className={`absolute top-0 left-0 size-4 rounded-full border-2 max-lg:top-1 ${
                isBuilt ? "border-ink bg-ink" : "border-dashed border-edge"
              }`}
            />
            {index < steps.length - 1 && <span aria-hidden className={line} />}
            <p className={`text-lg font-semibold ${isBuilt ? "" : "text-soft"}`}>{title}</p>
            <p className="text-soft">{isBuilt ? text : `${text}. Not built yet`}</p>
          </li>
        );
      })}
    </ol>
  );
}
