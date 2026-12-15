"use client";

import { FormEvent, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { authenticatedFetch } from "@/lib/api";

type Match = { shop_id: string; shop_name: string; listing_id: string; score: number; explanation: Record<string, number | string> };

export default function MatchesPage() {
  const [listingId, setListingId] = useState("");
  const [matches, setMatches] = useState<Match[]>([]);
  const [error, setError] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    const result = await authenticatedFetch<{ matches: Match[] }>("/matches/rank", {
      method: "POST",
      body: JSON.stringify({ listing_id: listingId, limit: 10, is_simulated: true }),
    });
    if (result.ok) setMatches(result.data.matches);
    else setError(result.error.message);
  }

  return (
    <AppShell>
      <h1 className="text-3xl font-bold">Buyer-shop matches</h1>
      <form onSubmit={submit} className="mt-6 flex max-w-xl gap-3">
        <input className="flex-1 rounded border px-3 py-2" placeholder="Inventory listing ID" value={listingId} onChange={(event) => setListingId(event.target.value)} required />
        <button className="rounded-lg bg-emerald-700 px-4 py-2 text-white">Rank matches</button>
      </form>
      {error && <p className="mt-4 rounded bg-red-50 p-3 text-red-700">{error}</p>}
      <div className="mt-6 space-y-3">
        {matches.map((match) => (
          <article key={match.shop_id} className="rounded-xl border bg-white p-4">
            <div className="flex justify-between"><h2 className="font-semibold">{match.shop_name}</h2><strong>{(match.score * 100).toFixed(1)}%</strong></div>
            <p className="mt-2 text-sm text-slate-600">
              Category similarity: {match.explanation.category_similarity}; location: {match.explanation.location_fit}; price: {match.explanation.price_compatibility}; demand: {match.explanation.demand_signal}
            </p>
          </article>
        ))}
      </div>
    </AppShell>
  );
}
