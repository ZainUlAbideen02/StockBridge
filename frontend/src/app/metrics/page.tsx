"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { authenticatedFetch } from "@/lib/api";

type Metrics = {
  model: { accuracy: number; precision: number; recall: number; f1: number; confusion_matrix: number[][] } | null;
  inventory: { total: number; active: number; simulated: number };
  offers: { total: number; pending: number; accepted: number };
};

export default function MetricsPage() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    authenticatedFetch<Metrics>("/metrics").then((result) => {
      if (result.ok) setMetrics(result.data);
      else setError(result.error.message);
    });
  }, []);

  return (
    <AppShell>
      <h1 className="text-3xl font-bold">Marketplace metrics</h1>
      {error && <p className="mt-4 rounded bg-red-50 p-3 text-red-700">{error}</p>}
      {!metrics?.model && <p className="mt-6 rounded border p-4 text-slate-600">No trained model evaluation artifact is available yet.</p>}
      {metrics?.model && (
        <section className="mt-6 grid gap-4 md:grid-cols-2">
          <article className="rounded-xl border bg-white p-5">
            <h2 className="font-semibold">Model evaluation</h2>
            <div className="mt-4 space-y-3">
              {(["accuracy", "precision", "recall", "f1"] as const).map((name) => (
                <div key={name}>
                  <div className="mb-1 flex justify-between text-sm"><span className="capitalize">{name}</span><span>{(metrics.model![name] * 100).toFixed(1)}%</span></div>
                  <div className="h-3 overflow-hidden rounded bg-slate-100"><div className="h-full bg-emerald-600" style={{ width: `${metrics.model![name] * 100}%` }} /></div>
                </div>
              ))}
            </div>
          </article>
          <article className="rounded-xl border bg-white p-5">
            <h2 className="font-semibold">Confusion matrix</h2>
            <div className="mt-4 grid grid-cols-2 gap-2 text-center">
              {metrics.model.confusion_matrix.flat().map((value, index) => (
                <div key={index} className="rounded bg-slate-100 p-4 text-lg font-bold">{value}</div>
              ))}
            </div>
          </article>
        </section>
      )}
      {metrics && (
        <section className="mt-6 grid gap-4 sm:grid-cols-3">
          <article className="rounded-xl border bg-white p-5"><p className="text-sm text-slate-600">Inventory listings</p><strong className="text-2xl">{metrics.inventory.total}</strong></article>
          <article className="rounded-xl border bg-white p-5"><p className="text-sm text-slate-600">Active listings</p><strong className="text-2xl">{metrics.inventory.active}</strong></article>
          <article className="rounded-xl border bg-white p-5"><p className="text-sm text-slate-600">Offers</p><strong className="text-2xl">{metrics.offers.total}</strong></article>
        </section>
      )}
    </AppShell>
  );
}
