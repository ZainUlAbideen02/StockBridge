const TRADE_MODES = [
  {
    name: "Cash Sales",
    badge: "Direct Liquidation",
    description:
      "Sell surplus lots at wholesale-friendly prices to recover working capital quickly. Payment statuses are simulated in v1.",
  },
  {
    name: "Inventory Swaps",
    badge: "Zero-Cash Trade",
    description:
      "Exchange slow-moving stock directly for items another verified shop wants to clear, balancing assortments without cash outflow.",
  },
  {
    name: "Mixed Offers",
    badge: "Flexible Settlement",
    description:
      "Combine partial inventory swaps with a simulated cash balance when two lots do not match dollar-for-dollar.",
  },
];

export function TradeModesSection() {
  return (
    <section id="trade-modes" className="border-b border-slate-200 bg-white py-16 sm:py-20">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">
            Selling and swapping built for real shop needs
          </h2>
          <p className="mt-3 text-base text-slate-600">
            Shops are not forced into cash-only discounting. StockBridge supports
            three flexible deal structures across all retail categories.
          </p>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {TRADE_MODES.map((mode) => (
            <article
              key={mode.name}
              className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs"
            >
              <span className="inline-block rounded-md bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">
                {mode.badge}
              </span>
              <h3 className="mt-4 text-lg font-semibold text-slate-900">
                {mode.name}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">
                {mode.description}
              </p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
