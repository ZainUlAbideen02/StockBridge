import Link from "next/link";

const NAV_LINKS = [
  { href: "#problem", label: "Why StockBridge" },
  { href: "#workflow", label: "Workflow" },
  { href: "#trade-modes", label: "Trade Modes" },
  { href: "#trust-ai", label: "AI & Verification" },
];

export function Navbar() {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-600 text-sm font-bold text-white shadow-sm">
            SB
          </span>
          <span className="text-lg font-semibold tracking-tight text-slate-900">
            StockBridge
          </span>
        </Link>

        <nav aria-label="Primary" className="hidden items-center gap-6 md:flex">
          {NAV_LINKS.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="text-sm font-medium text-slate-600 transition-colors hover:text-slate-950"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <span className="hidden rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-800 sm:inline-flex">
            B2B Retail Marketplace
          </span>
        </div>
      </div>
    </header>
  );
}
