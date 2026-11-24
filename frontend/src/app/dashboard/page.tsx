"use client";

/**
 * dashboard/page.tsx
 * ------------------
 * The main seller dashboard. It:
 *   - loads all accounts from the API
 *   - shows the "Add account" form
 *   - shows the accounts table (with status buttons)
 *   - shows a small summary (how many Available / Reserved / Sold)
 */

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Account, getAccounts } from "@/lib/api";
import { getToken, getUser, clearAuth, AuthUser } from "@/lib/auth";
import AddAccountForm from "@/components/AddAccountForm";
import AccountsTable from "@/components/AccountsTable";

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // If not logged in, send the user to the login page.
  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
    } else {
      setUser(getUser());
      setCheckingAuth(false);
    }
  }, [router]);

  // Log out: forget the token and go to login.
  function logout() {
    clearAuth();
    router.replace("/login");
  }

  // Load accounts from the API.
  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setAccounts(await getAccounts());
    } catch {
      setError(
        "Cannot reach the API. Make sure the backend is running on http://127.0.0.1:8000",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  // Load accounts once we know the user is logged in.
  useEffect(() => {
    if (!checkingAuth) {
      load();
    }
  }, [checkingAuth, load]);

  // While we check the login, show nothing (avoids a flash of the page).
  if (checkingAuth) {
    return <p className="py-20 text-center text-gray-500">Loading…</p>;
  }

  // Count how many of each status (for the summary cards).
  const count = (s: Account["status"]) =>
    accounts.filter((a) => a.status === s).length;

  return (
    <main className="mx-auto max-w-5xl px-4 py-8">
      <header className="mb-6 flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            MLBB Account Dashboard
          </h1>
          <p className="text-sm text-gray-500">
            Manage your accounts in one place.
          </p>
        </div>
        <div className="flex items-center gap-3">
          {user && (
            <span className="text-sm text-gray-600">
              Hi, <strong>{user.username}</strong>
            </span>
          )}
          <Link
            href="/dashboard/skin-library"
            className="rounded border border-gray-300 bg-white px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-100"
          >
            Skin library
          </Link>
          <button
            onClick={logout}
            className="rounded border border-gray-300 bg-white px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-100"
          >
            Log out
          </button>
        </div>
      </header>

      {/* Summary cards */}
      <div className="mb-6 grid grid-cols-3 gap-3">
        <SummaryCard label="Available" value={count("Available")} color="text-green-600" />
        <SummaryCard label="Reserved" value={count("Reserved")} color="text-yellow-600" />
        <SummaryCard label="Sold" value={count("Sold")} color="text-gray-500" />
      </div>

      {/* Add form */}
      <div className="mb-6">
        <AddAccountForm onAdded={load} />
      </div>

      {/* Table */}
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-800">All accounts</h2>
        <button
          onClick={load}
          className="rounded border border-gray-300 bg-white px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-100"
        >
          Refresh
        </button>
      </div>

      {loading && <p className="py-6 text-center text-gray-500">Loading…</p>}
      {error && (
        <p className="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}
      {!loading && !error && (
        <AccountsTable accounts={accounts} onChanged={load} />
      )}
    </main>
  );
}

function SummaryCard({
  label,
  value,
  color,
}: {
  label: string;
  value: number;
  color: string;
}) {
  return (
    <div className="rounded-lg border border-gray-200 bg-white p-4 text-center">
      <div className={`text-2xl font-bold ${color}`}>{value}</div>
      <div className="text-xs text-gray-500">{label}</div>
    </div>
  );
}
