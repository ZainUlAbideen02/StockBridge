"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { authenticatedFetch } from "@/lib/api";

type Shop = { id: string; shop_name: string; location: string; verification_status: string };

export default function AdminPage() {
  const [shops, setShops] = useState<Shop[]>([]);
  const [offers, setOffers] = useState<{ id: string; status: string }[]>([]);
  const [audit, setAudit] = useState<unknown[]>([]);
  const [error, setError] = useState("");

  async function load() {
    const shopResult = await authenticatedFetch<Shop[]>("/admin/shops");
    if (shopResult.ok) setShops(shopResult.data);
    else setError(shopResult.error.message);
    const offerResult = await authenticatedFetch<{ id: string; status: string }[]>("/admin/offers");
    if (offerResult.ok) setOffers(offerResult.data);
    const auditResult = await authenticatedFetch<unknown[]>("/admin/audit");
    if (auditResult.ok) setAudit(auditResult.data);
  }

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  async function setStatus(id: string, action: "approve" | "reject" | "suspend") {
    const result = await authenticatedFetch<Shop>(`/shops/admin/${id}/${action}`, { method: "PATCH" });
    if (result.ok) await load();
    else setError(result.error.message);
  }

  return (
    <AppShell>
      <h1 className="text-3xl font-bold">Admin dashboard</h1>
      {error && <p className="mt-4 rounded bg-red-50 p-3 text-red-700">{error}</p>}
      <section className="mt-6">
        <h2 className="text-xl font-semibold">Shop verification</h2>
        <div className="mt-3 space-y-3">
          {shops.map((shop) => (
            <article key={shop.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-white p-4">
              <div><strong>{shop.shop_name}</strong><p className="text-sm text-slate-600">{shop.location} · {shop.verification_status}</p></div>
              <div className="flex gap-2">
                <button onClick={() => setStatus(shop.id, "approve")} className="rounded bg-emerald-700 px-3 py-1 text-sm text-white">Approve</button>
                <button onClick={() => setStatus(shop.id, "reject")} className="rounded border px-3 py-1 text-sm">Reject</button>
                <button onClick={() => setStatus(shop.id, "suspend")} className="rounded border px-3 py-1 text-sm">Suspend</button>
              </div>
            </article>
          ))}
        </div>
      </section>
      <section className="mt-8"><h2 className="text-xl font-semibold">Offers</h2><p className="mt-2 text-sm">Simulated offers: {offers.length}</p></section>
      <section className="mt-8"><h2 className="text-xl font-semibold">Audit records</h2><p className="mt-2 text-sm">{audit.length} records</p></section>
    </AppShell>
  );
}
