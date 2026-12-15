"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { fetchApi, setToken } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    const body = new URLSearchParams({ username, password });
    const result = await fetchApi<{ access_token: string }>("/auth/token", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body,
    });
    setLoading(false);
    if (!result.ok) {
      setError(result.error.message);
      return;
    }
    setToken(result.data.access_token);
    router.push("/dashboard");
  }

  return (
    <main className="mx-auto max-w-md px-5 py-16">
      <h1 className="text-3xl font-bold">Log in</h1>
      <form onSubmit={handleSubmit} className="mt-6 space-y-4 rounded-xl border p-5">
        <input className="w-full rounded border px-3 py-2" placeholder="Username or email" value={username} onChange={(event) => setUsername(event.target.value)} required />
        <input className="w-full rounded border px-3 py-2" type="password" placeholder="Password" value={password} onChange={(event) => setPassword(event.target.value)} required />
        {error && <p className="rounded bg-red-50 p-3 text-sm text-red-700">{error}</p>}
        <button className="w-full rounded-lg bg-emerald-700 px-4 py-2 text-white" disabled={loading}>
          {loading ? "Logging in..." : "Log in"}
        </button>
      </form>
      <p className="mt-4 text-sm">Need an account? <Link className="text-emerald-700" href="/register">Register</Link></p>
    </main>
  );
}
