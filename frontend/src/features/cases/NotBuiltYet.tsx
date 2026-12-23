const panels = [
  ["Refund calculation", "The refund, deadline and any compensation, worked out by fixed rules."],
  ["Approval", "An approver will approve or reject the refund here."],
  ["Complaint reading", "The amount, date and payee picked out of the complaint text."],
];

export function NotBuiltYet() {
  return (
    <div className="space-y-4">
      {panels.map(([title, plan]) => (
        <section key={title} aria-label={title} className="text-soft">
          <div className="flex items-baseline justify-between gap-3 border-b border-dashed border-edge pb-1">
            <h2 className="font-semibold">{title}</h2>
            <p className="text-sm whitespace-nowrap">Not built yet</p>
          </div>
          <p className="pt-1 text-sm">{plan}</p>
        </section>
      ))}
    </div>
  );
}
