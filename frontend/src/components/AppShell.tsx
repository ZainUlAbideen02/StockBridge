"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useState } from "react";
import { getToken, setToken } from "@/lib/api";

const links = [
  ["/dashboard", "Dashboard"],
  ["/shops", "My shop"],
  ["/inventory", "Inventory"],
  ["/predictions", "Predictions"],
  ["/matches", "Matches"],
  ["/offers", "Offers"],
  ["/statuses", "Status timelines"],
  ["/metrics", "Metrics"],
  ["/admin", "Admin"],
];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => setReady(true), 0);
    return () => window.clearTimeout(timer);
  }, []);

  function logout() {
    setToken(null);
    router.push("/login");
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4">
          <Link href="/dashboard" className="text-xl font-bold text-emerald-700">
            StockBridge
          </Link>
          {ready && getToken() ? (
            <button
              type="button"
              onClick={logout}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              Log out
            </button>
          ) : (
            <Link href="/login" className="rounded-lg bg-emerald-700 px-3 py-2 text-sm text-white">
              Log in
            </Link>
          )}
        </div>
      </header>
      <div className="mx-auto grid max-w-7xl gap-6 px-5 py-6 md:grid-cols-[180px_1fr]">
        <nav className="flex gap-2 overflow-x-auto md:flex-col">
          {links.map(([href, label]) => (
            <Link
              key={href}
              href={href}
              className={`whitespace-nowrap rounded-lg px-3 py-2 text-sm ${
                pathname === href
                  ? "bg-emerald-100 font-semibold text-emerald-800"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {label}
            </Link>
          ))}
        </nav>
        <main>{children}</main>
      </div>
    </div>
  );
}
