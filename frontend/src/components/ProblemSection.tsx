const CHALLENGES = [
  {
    title: "Capital Locked on Shelves",
    description:
      "Seasonal shifts, sizing leftovers, and over-ordered batches tie up cash that independent shops need for fresh stock.",
  },
  {
    title: "Fragmented B2B Discovery",
    description:
      "Small retailers rarely have an easy way to find neighboring or complementary shops that can actually sell their surplus.",
  },
  {
    title: "Uncertain Sell-Through Timing",
    description:
      "Without historical demand signals, shop owners struggle to know whether an item will clear in time or sit as dead stock.",
  },
];

export function ProblemSection() {
  return (
    <section id="problem" className="border-b border-slate-200 bg-white py-16 sm:py-20">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">
            Why independent shops lose margin to dead stock
          </h2>
          <p className="mt-3 text-base text-slate-600">
            Unlike large retail chains, independent stores lack internal transfer
            networks. StockBridge provides a shared, category-agnostic B2B marketplace.
          </p>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {CHALLENGES.map((item) => (
            <article
              key={item.title}
              className="rounded-xl border border-slate-200 bg-slate-50/70 p-6"
            >
              <h3 className="text-lg font-semibold text-slate-900">{item.title}</h3>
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
