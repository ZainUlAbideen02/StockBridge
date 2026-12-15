export function HeroSection() {
  return (
    <section className="relative overflow-hidden border-b border-slate-200 bg-gradient-to-b from-slate-50 via-white to-white">
      <div className="mx-auto grid max-w-6xl gap-10 px-4 py-16 sm:px-6 md:py-24 lg:grid-cols-12 lg:items-center">
        <div className="lg:col-span-7">
          <p className="inline-flex items-center rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-semibold uppercase tracking-wider text-emerald-700 shadow-xs">
            Built for Independent Retail Shops
          </p>
          <h1 className="mt-5 text-4xl font-bold tracking-tight text-slate-950 sm:text-5xl">
            Move surplus inventory before it becomes dead stock.
          </h1>
          <p className="mt-5 max-w-2xl text-lg leading-relaxed text-slate-600">
            StockBridge connects verified independent shops across all retail
            categories to sell, swap, or combine offers on slow-moving stock—guided
            by AI sell-through prediction and buyer-shop matching.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-4">
            <a
              href="#workflow"
              className="rounded-lg bg-slate-900 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-slate-800"
            >
              Explore the Workflow
            </a>
            <a
              href="#trust-ai"
              className="rounded-lg border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-800 transition hover:bg-slate-50"
            >
              How AI &amp; Admin Checks Work
            </a>
          </div>
        </div>

        <div className="lg:col-span-5">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500">
              Platform Scope (v1 Foundation)
            </h2>
            <dl className="mt-4 space-y-4 text-sm">
              <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-3">
                <dt className="font-medium text-slate-700">Retail Coverage</dt>
                <dd className="text-right text-slate-600">
                  All categories via shared inventory fields
                </dd>
              </div>
              <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-3">
                <dt className="font-medium text-slate-700">Exchange Options</dt>
                <dd className="text-right text-slate-600">
                  Cash sales, swaps &amp; mixed offers
                </dd>
              </div>
              <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-3">
                <dt className="font-medium text-slate-700">Shop Onboarding</dt>
                <dd className="text-right text-slate-600">
                  Admin approval required before trading
                </dd>
              </div>
              <div className="flex items-start justify-between gap-4">
                <dt className="font-medium text-slate-700">Fulfillment &amp; Pay</dt>
                <dd className="text-right text-slate-600">
                  Simulated statuses (no real money or couriers)
                </dd>
              </div>
            </dl>
          </div>
        </div>
      </div>
    </section>
  );
}
