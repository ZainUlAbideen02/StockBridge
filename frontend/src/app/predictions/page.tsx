"use client";

import { FormEvent, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { authenticatedFetch } from "@/lib/api";

export default function PredictionsPage() {
  const [values, setValues] = useState({ recency_days: "30", purchase_frequency: "5", average_quantity: "10", average_price: "25", category_demand_velocity: "2", product_popularity: "5" });
  const [result, setResult] = useState<{ prediction: number; probability: number; model_version: string } | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    const body = Object.fromEntries(Object.entries(values).map(([key, value]) => [key, Number(value)]));
    const response = await authenticatedFetch<typeof result>("/predictions/sell-through", {
      method: "POST",
      body: JSON.stringify({ ...body, is_simulated: true }),
    });
    setLoading(false);
    if (response.ok) setResult(response.data);
    else setError(response.error.message);
  }

  return (
    <AppShell>
      <h1 className="text-3xl font-bold">Sell-through prediction</h1>
      <p className="mt-2 text-sm text-slate-600">Simulated result · No live model claim unless a trained artifact exists.</p>
      <form onSubmit={submit} className="mt-6 grid max-w-2xl gap-3 rounded-xl border bg-white p-5 sm:grid-cols-2">
        {Object.entries(values).map(([key, value]) => (
          <label key={key} className="text-sm capitalize">
            {key.replaceAll("_", " ")}
            <input className="mt-1 block w-full rounded border px-3 py-2" type="number" step="0.01" value={value} onChange={(event) => setValues({ ...values, [key]: event.target.value })} />
          </label>
        ))}
        <button disabled={loading} className="rounded-lg bg-emerald-700 px-4 py-2 text-white sm:col-span-2">
          {loading ? "Predicting..." : "Request prediction"}
        </button>
      </form>
      {error && <p className="mt-4 rounded bg-red-50 p-3 text-red-700">{error}</p>}
      {result && (
        <div className="mt-6 max-w-2xl rounded-xl border bg-white p-5">
          <p className="text-sm text-slate-600">Model {result.model_version}</p>
          <p className="mt-2 text-2xl font-bold">{result.prediction === 1 ? "Likely sell-through" : "Lower sell-through likelihood"}</p>
          <p className="mt-2">Probability: {(result.probability * 100).toFixed(1)}%</p>
        </div>
      )}
    </AppShell>
  );
}
