"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { authenticatedFetch } from "@/lib/api";

export default function StatusPage() {
  const [payments, setPayments] = useState<{ id: string; status: string; is_simulated: boolean }[]>([]);
  const [deliveries, setDeliveries] = useState<{ id: string; status: string; is_simulated: boolean }[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    authenticatedFetch<{ id: string; status: string; is_simulated: boolean }[]>("/payments").then((result) => {
      if (result.ok) setPayments(result.data);
      else setError(result.error.message);
    });
    authenticatedFetch<{ id: string; status: string; is_simulated: boolean }[]>("/delivery").then((result) => {
      if (result.ok) setDeliveries(result.data);
      else setError(result.error.message);
    });
  }, []);

  const paymentSteps = ["pending", "confirmed", "failed", "refunded"];
  const deliverySteps = ["pending", "dispatched", "in_transit", "delivered", "confirmed"];

  return (
    <AppShell>
      <h1 className="text-3xl font-bold">Simulated status timelines</h1>
      {error && <p className="mt-4 rounded bg-red-50 p-3 text-red-700">{error}</p>}
      <section className="mt-6 grid gap-4 md:grid-cols-2">
        <article className="rounded-xl border bg-white p-5">
          <h2 className="font-semibold">Payments</h2>
          {payments.map((payment) => (
            <div key={payment.id} className="mt-4">
              <p className="mb-2 text-sm">Simulated · {payment.status}</p>
              <div className="flex flex-wrap gap-2">{paymentSteps.map((step) => <span key={step} className={`rounded-full px-2 py-1 text-xs ${step === payment.status ? "bg-emerald-700 text-white" : "bg-slate-100"}`}>{step}</span>)}</div>
            </div>
          ))}
          {!payments.length && <p className="mt-3 text-sm text-slate-600">No simulated payments yet.</p>}
        </article>
        <article className="rounded-xl border bg-white p-5">
          <h2 className="font-semibold">Delivery</h2>
          {deliveries.map((delivery) => (
            <div key={delivery.id} className="mt-4">
              <p className="mb-2 text-sm">Simulated · {delivery.status}</p>
              <div className="flex flex-wrap gap-2">{deliverySteps.map((step) => <span key={step} className={`rounded-full px-2 py-1 text-xs ${step === delivery.status ? "bg-emerald-700 text-white" : "bg-slate-100"}`}>{step}</span>)}</div>
            </div>
          ))}
          {!deliveries.length && <p className="mt-3 text-sm text-slate-600">No simulated deliveries yet.</p>}
        </article>
      </section>
    </AppShell>
  );
}
