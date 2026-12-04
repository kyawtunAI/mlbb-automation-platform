"use client";

/**
 * signup/page.tsx
 * ---------------
 * The sign-up screen. Creates a new seller account, then logs in
 * automatically and opens the dashboard.
 */

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { register, login } from "@/lib/api";
import { saveAuth } from "@/lib/auth";

export default function SignupPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await register(username, email, password);
      // Log in right away so the user goes straight to the dashboard.
      const res = await login(username, password);
      saveAuth(res.access_token, res.user);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not sign up.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center px-4 py-16">
      <div className="mb-6 flex flex-col items-center text-center">
        <span className="klogo mb-3 !h-12 !w-12 text-xl">K</span>
        <h1 className="kbrand text-3xl font-extrabold">K-Era MLBB</h1>
        <p className="mt-1.5 text-[11px] font-semibold uppercase tracking-[0.2em] text-slate-400">
          MLBB AI Account Automation for Sellers
        </p>
        <p className="mt-2 text-sm text-slate-500">Start selling in a minute.</p>
      </div>

      <form onSubmit={handleSubmit} className="kcard space-y-4 p-6">
        <div>
          <label className="klabel">Username</label>
          <input
            className="kinput"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />
        </div>
        <div>
          <label className="klabel">Email (optional)</label>
          <input
            type="email"
            className="kinput"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <div>
          <label className="klabel">Password</label>
          <input
            type="password"
            className="kinput"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={6}
          />
        </div>

        {error && <p className="text-sm text-rose-600">{error}</p>}

        <button type="submit" disabled={busy} className="kbtn-primary w-full">
          {busy ? "Creating…" : "Create account"}
        </button>
      </form>

      <p className="mt-4 text-center text-sm text-slate-500">
        Already have an account?{" "}
        <Link href="/login" className="font-medium text-indigo-600 hover:underline">
          Log in
        </Link>
      </p>
    </main>
  );
}
