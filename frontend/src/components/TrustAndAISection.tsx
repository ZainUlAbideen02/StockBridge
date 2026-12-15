const CAPABILITIES = [
  {
    title: "Admin Verification Gate",
    status: "Role-Based Governance",
    description:
      "Both regular shop users and administrators have dedicated roles. Shops must pass admin review before listing inventory or participating in trades.",
  },
  {
    title: "AI Sell-Through Prediction",
    status: "Planned 5-Stage ML Pipeline",
    description:
      "Designed to estimate whether a listed item will sell within a selected time window using public transaction data and labeled marketplace records. Model training and evaluation are scheduled for upcoming milestones.",
  },
  {
    title: "AI Buyer-Shop Matching",
    status: "Planned Recommendation Engine",
    description:
      "Designed to pair surplus listings with buyer shops whose category mix and demand profile fit the stock, reducing manual search time.",
  },
];

export function TrustAndAISection() {
  return (
    <section id="trust-ai" className="border-b border-slate-200 bg-slate-50 py-16 sm:py-20">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">
            Admin verification and AI decision support
          </h2>
          <p className="mt-3 text-base text-slate-600">
            Trust starts with verified participants, while upcoming ML stages
            provide transparent sell-through and matching signals.
          </p>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {CAPABILITIES.map((item) => (
            <article
              key={item.title}
              className="rounded-xl border border-slate-200 bg-white p-6"
            >
              <span className="inline-block rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-800">
                {item.status}
              </span>
              <h3 className="mt-4 text-lg font-semibold text-slate-900">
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
