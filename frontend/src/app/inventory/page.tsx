"use client";

import { FormEvent, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { authenticatedFetch } from "@/lib/api";

type Listing = { id: string; product_name: string; category: string; quantity: number; asking_price: number; listing_status: string; location: string };

export default function InventoryPage() {
  const [listings, setListings] = useState<Listing[]>([]);
  const [error, setError] = useState("");
  const [productName, setProductName] = useState("");
  const [category, setCategory] = useState("");
  const [location, setLocation] = useState("");
  const [quantity, setQuantity] = useState("1");
  const [cost, setCost] = useState("1");
  const [price, setPrice] = useState("1");

  async function load() {
    const result = await authenticatedFetch<Listing[]>("/inventory");
    if (result.ok) setListings(result.data);
    else setError(result.error.message);
  }

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  async function create(event: FormEvent) {
    event.preventDefault();
    setError("");
    const result = await authenticatedFetch<Listing>("/inventory", {
      method: "POST",
      body: JSON.stringify({
        category,
        product_name: productName,
        description: "Simulated marketplace inventory",
        quantity: Number(quantity),
        condition: "used",
        unit_cost: Number(cost),
        asking_price: Number(price),
        location,
        inventory_age_days: 30,
        target_sell_through_days: 30,
        listing_status: "active",
        is_simulated: true,
      }),
    });
    if (result.ok) { setProductName(""); await load(); }
    else setError(result.error.message);
  }

  async function removeListing(id: string) {
    const result = await authenticatedFetch(`/inventory/${id}`, { method: "DELETE" });
    if (result.ok) await load();
    else setError(result.error.message);
  }

  return (
    <AppShell>
      <h1 className="text-3xl font-bold">Inventory</h1>
      <form onSubmit={create} className="mt-6 grid gap-3 rounded-xl border bg-white p-5 md:grid-cols-3">
        <input className="rounded border px-3 py-2" placeholder="Product name" value={productName} onChange={(event) => setProductName(event.target.value)} required />
        <input className="rounded border px-3 py-2" placeholder="Category" value={category} onChange={(event) => setCategory(event.target.value)} required />
        <input className="rounded border px-3 py-2" placeholder="Location" value={location} onChange={(event) => setLocation(event.target.value)} required />
        <input className="rounded border px-3 py-2" type="number" min="1" value={quantity} onChange={(event) => setQuantity(event.target.value)} />
        <input className="rounded border px-3 py-2" type="number" min="0.01" step="0.01" value={cost} onChange={(event) => setCost(event.target.value)} />
        <input className="rounded border px-3 py-2" type="number" min="0.01" step="0.01" value={price} onChange={(event) => setPrice(event.target.value)} />
        <button className="rounded-lg bg-emerald-700 px-4 py-2 text-white md:col-span-3">Create listing</button>
      </form>
      {error && <p className="mt-4 rounded bg-red-50 p-3 text-red-700">{error}</p>}
      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {listings.map((listing) => (
          <article key={listing.id} className="rounded-xl border bg-white p-4">
            <h2 className="font-semibold">{listing.product_name}</h2>
            <p className="text-sm text-slate-600">{listing.category} · {listing.location}</p>
            <p className="mt-2 text-sm">Quantity {listing.quantity} · ${listing.asking_price}</p>
            <p className="mt-1 text-xs uppercase text-emerald-700">Simulated · {listing.listing_status}</p>
            <button onClick={() => removeListing(listing.id)} className="mt-3 rounded border px-3 py-1 text-sm text-red-700">Delete</button>
          </article>
        ))}
      </div>
    </AppShell>
  );
}
