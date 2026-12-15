"use client";

import { FormEvent, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { authenticatedFetch } from "@/lib/api";

type Offer = { id: string; listing_id: string; offer_type: string; status: string; cash_amount: number | null; is_simulated: boolean };

export default function OffersPage() {
  const [offers, setOffers] = useState<Offer[]>([]);
  const [recipient, setRecipient] = useState("");
  const [listing, setListing] = useState("");
  const [kind, setKind] = useState("purchase");
  const [cash, setCash] = useState("0");
  const [error, setError] = useState("");

  async function load() {
    const result = await authenticatedFetch<Offer[]>("/offers");
    if (result.ok) setOffers(result.data);
    else setError(result.error.message);
  }

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  async function create(event: FormEvent) {
    event.preventDefault();
    setError("");
    const result = await authenticatedFetch<Offer>("/offers", {
      method: "POST",
      body: JSON.stringify({ recipient_shop_id: recipient, listing_id: listing, offer_type: kind, cash_amount: Number(cash), is_simulated: true }),
    });
    if (result.ok) await load();
    else setError(result.error.message);
  }

  async function update(id: string, status: string) {
    const result = await authenticatedFetch<Offer>(`/offers/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    if (result.ok) await load();
    else setError(result.error.message);
  }

  return (
    <AppShell>
      <h1 className="text-3xl font-bold">Simulated offers</h1>
      <form onSubmit={create} className="mt-6 grid max-w-2xl gap-3 rounded-xl border bg-white p-5 sm:grid-cols-2">
        <input className="rounded border px-3 py-2" placeholder="Recipient approved shop ID" value={recipient} onChange={(event) => setRecipient(event.target.value)} required />
        <input className="rounded border px-3 py-2" placeholder="Listing ID" value={listing} onChange={(event) => setListing(event.target.value)} required />
        <select className="rounded border px-3 py-2" value={kind} onChange={(event) => setKind(event.target.value)}>
          <option value="purchase">Purchase</option>
          <option value="swap">Inventory swap</option>
          <option value="mixed">Mixed cash + inventory</option>
        </select>
        <input className="rounded border px-3 py-2" type="number" min="0" step="0.01" value={cash} onChange={(event) => setCash(event.target.value)} />
        <button className="rounded-lg bg-emerald-700 px-4 py-2 text-white sm:col-span-2">Create offer</button>
      </form>
      {error && <p className="mt-4 rounded bg-red-50 p-3 text-red-700">{error}</p>}
      <div className="mt-6 space-y-3">
        {offers.map((offer) => (
          <article key={offer.id} className="rounded-xl border bg-white p-4">
            <p className="font-semibold capitalize">{offer.offer_type} offer · {offer.status}</p>
            <p className="text-sm text-slate-600">Simulated workflow · Listing {offer.listing_id}</p>
            <div className="mt-3 flex gap-2">
              <button onClick={() => update(offer.id, "accepted")} className="rounded border px-3 py-1 text-sm">Accept</button>
              <button onClick={() => update(offer.id, "counteroffer")} className="rounded border px-3 py-1 text-sm">Counter</button>
              <button onClick={() => update(offer.id, "rejected")} className="rounded border px-3 py-1 text-sm">Reject</button>
              <button onClick={() => update(offer.id, "cancelled")} className="rounded border px-3 py-1 text-sm">Cancel</button>
            </div>
          </article>
        ))}
      </div>
    </AppShell>
  );
}
