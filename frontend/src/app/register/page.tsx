"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { fetchApi } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    if (password.length < 8) {
      setError("Password must contain at least 8 characters.");
      return;
    }
    const result = await fetchApi("/auth/register", {
      method: "POST",
      body: JSON.stringify({ username, email, password }),
    });
    if (!result.ok) {
      setError(result.error.message);
      return;
    }
    router.push("/login");
  }

  return (
    <main className="mx-auto max-w-md px-5 py-16">
      <h1 className="text-3xl font-bold">Create an account</h1>
      <form onSubmit={handleSubmit} className="mt-6 space-y-4 rounded-xl border p-5">
        <input className="w-full rounded border px-3 py-2" placeholder="Username" value={username} onChange={(event) => setUsername(event.target.value)} required />
        <input className="w-full rounded border px-3 py-2" type="email" placeholder="Email" value={email} onChange={(event) => setEmail(event.target.value)} required />
        <input className="w-full rounded border px-3 py-2" type="password" placeholder="Strong password" value={password} onChange={(event) => setPassword(event.target.value)} required />
        {error && <p className="rounded bg-red-50 p-3 text-sm text-red-700">{error}</p>}
        <button className="w-full rounded-lg bg-emerald-700 px-4 py-2 text-white">Register</button>
      </form>
      <p className="mt-4 text-sm">Already registered? <Link className="text-emerald-700" href="/login">Log in</Link></p>
    </main>
  );
}
