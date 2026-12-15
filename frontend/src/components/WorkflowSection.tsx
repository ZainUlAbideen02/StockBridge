const WORKFLOW_STEPS = [
  {
    step: "01",
    title: "Admin Shop Verification",
    description:
      "Shops register and await admin approval before they can list surplus inventory or submit trade offers.",
  },
  {
    step: "02",
    title: "Standardized Surplus Listing",
    description:
      "Sellers list items from any retail category using common fields such as quantity, condition, unit cost, and target window.",
  },
  {
    step: "03",
    title: "AI Sell-Through & Matching",
    description:
      "Planned ML modules estimate whether an item will sell in the chosen time window and rank suitable buyer shops.",
  },
  {
    step: "04",
    title: "Offers, Simulated Pay & Delivery",
    description:
      "Shops negotiate cash, swap, or mixed offers, then track simulated payment, delivery coordination, and exchange completion.",
  },
];

export function WorkflowSection() {
  return (
    <section id="workflow" className="border-b border-slate-200 bg-slate-50 py-16 sm:py-20">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">
            Surplus inventory workflow
          </h2>
          <p className="mt-3 text-base text-slate-600">
            Every exchange follows a structured lifecycle from verification to
            completed handoff.
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {WORKFLOW_STEPS.map((item) => (
            <article
              key={item.step}
              className="flex flex-col rounded-xl border border-slate-200 bg-white p-6 shadow-xs"
            >
              <span className="text-xs font-bold tracking-widest text-emerald-700">
                STEP {item.step}
              </span>
              <h3 className="mt-3 text-lg font-semibold text-slate-900">
                {item.title}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">
                {item.description}
              </p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
