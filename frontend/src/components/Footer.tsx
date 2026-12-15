export function Footer() {
  return (
    <footer className="bg-white py-10">
      <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 text-sm text-slate-500 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div>
          <p className="font-semibold text-slate-800">StockBridge</p>
          <p className="mt-1">
            Semester project prototype. Simulated shop, inventory, offer, payment,
            and delivery records are clearly labeled; no real money or courier
            integrations are active.
          </p>
        </div>
        <p className="shrink-0 text-xs text-slate-400">
          Milestone 1 &middot; Foundation Slice
        </p>
      </div>
    </footer>
  );
}
