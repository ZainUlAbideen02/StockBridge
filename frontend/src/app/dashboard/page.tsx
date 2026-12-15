"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { authenticatedFetch } from "@/lib/api";

export default function DashboardPage() {
  const [user, setUser] = useState<{ username: string } | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    authenticatedFetch<{ username: string }>("/auth/me").then((result) => {
      if (result.ok) setUser(result.data);
      else setError(result.error.message);
    });
  }, []);

  const cards = [
    ["Shop", "/shops", "Create or review your approved shop profile"],
    ["Inventory", "/inventory", "Create, edit, and manage surplus listings"],
    ["Predictions", "/predictions", "Request simulated sell-through predictions"],
    ["Matches", "/matches", "Rank compatible approved shops"],
    ["Offers", "/offers", "Trade, swap, or make mixed offers"],
  ];

  return (
    <AppShell>
      <h1 className="text-3xl font-bold">Dashboard</h1>
      {error && <p className="mt-4 rounded bg-red-50 p-3 text-red-700">{error}</p>}
      {user && <p className="mt-2 text-slate-600">Welcome, {user.username}</p>}
      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {cards.map(([title, href, description]) => (
          <Link key={href} href={href} className="rounded-xl border bg-white p-5 shadow-sm hover:border-emerald-500">
            <h2 className="font-semibold">{title}</h2>
            <p className="mt-2 text-sm text-slate-600">{description}</p>
          </Link>
        ))}
      </div>
    </AppShell>
  );
}
