"use client";

import { FormEvent, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { authenticatedFetch } from "@/lib/api";

type Shop = { id: string; shop_name: string; location: string; business_category: string; verification_status: string };

export default function ShopsPage() {
  const [shop, setShop] = useState<Shop | null>(null);
  const [name, setName] = useState("");
  const [contact, setContact] = useState("");
  const [location, setLocation] = useState("");
  const [category, setCategory] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    authenticatedFetch<Shop>("/shops/me").then((result) => {
      if (result.ok) setShop(result.data);
    });
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    const result = await authenticatedFetch<Shop>("/shops", {
      method: "POST",
      body: JSON.stringify({ shop_name: name, owner_contact: contact, location, business_category: category, is_simulated: true }),
    });
    if (result.ok) setShop(result.data);
    else setError(result.error.message);
  }

  return (
    <AppShell>
      <h1 className="text-3xl font-bold">My shop</h1>
      {shop ? (
        <div className="mt-6 rounded-xl border bg-white p-5">
          <h2 className="text-xl font-semibold">{shop.shop_name}</h2>
          <p className="mt-2 text-slate-600">{shop.location} · {shop.business_category}</p>
          <span className="mt-4 inline-block rounded-full bg-amber-100 px-3 py-1 text-sm text-amber-800">Status: {shop.verification_status}</span>
        </div>
      ) : (
        <form onSubmit={submit} className="mt-6 grid max-w-xl gap-3 rounded-xl border bg-white p-5">
          <input className="rounded border px-3 py-2" placeholder="Shop name" value={name} onChange={(event) => setName(event.target.value)} required />
          <input className="rounded border px-3 py-2" placeholder="Owner contact" value={contact} onChange={(event) => setContact(event.target.value)} required />
          <input className="rounded border px-3 py-2" placeholder="Location" value={location} onChange={(event) => setLocation(event.target.value)} required />
          <input className="rounded border px-3 py-2" placeholder="Business category" value={category} onChange={(event) => setCategory(event.target.value)} required />
          {error && <p className="rounded bg-red-50 p-3 text-red-700">{error}</p>}
          <button className="rounded-lg bg-emerald-700 px-4 py-2 text-white">Submit for approval</button>
        </form>
      )}
    </AppShell>
  );
}
