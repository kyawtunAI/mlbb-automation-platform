"use client";

/**
 * dashboard/page.tsx
 * ------------------
 * The hub. After login the seller lands here and sees:
 *   - a big "New account from screenshots" button (the main action)
 *   - summary counts (Available / Reserved / Sold)
 *   - every account as a card they can edit, change status, delete, or
 *     (soon) publish to Telegram.
 */

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Account, getAccounts, updateStatus, deleteAccount } from "@/lib/api";
import { getToken, getUser, clearAuth, AuthUser } from "@/lib/auth";
import ConfirmDialog from "@/components/ConfirmDialog";
import Toast from "@/components/Toast";

const STATUSES: Account["status"][] = ["Available", "Reserved", "Sold"];
const statusColor: Record<Account["status"], string> = {
  Available: "bg-green-100 text-green-800 border-green-300",
  Reserved: "bg-yellow-100 text-yellow-800 border-yellow-300",
  Sold: "bg-gray-200 text-gray-700 border-gray-300",
};

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [deleteId, setDeleteId] = useState<number | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [toast, setToast] = useState<{ message: string; kind: "success" | "error" } | null>(null);

  useEffect(() => {
    if (!getToken()) router.replace("/login");
    else {
      setUser(getUser());
      setCheckingAuth(false);
    }
  }, [router]);

  function logout() {
    clearAuth();
    router.replace("/login");
  }

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setAccounts(await getAccounts());
    } catch {
      setError("Cannot reach the API. Make sure the backend is running on port 8000.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!checkingAuth) load();
  }, [checkingAuth, load]);

  async function setStatus(id: number, status: Account["status"]) {
    setBusyId(id);
    try {
      await updateStatus(id, status);
      await load();
    } catch {
      setToast({ message: "Could not update status. Is the API running?", kind: "error" });
    } finally {
      setBusyId(null);
    }
  }

  async function handleDelete() {
    if (deleteId == null) return;
    setDeleting(true);
    try {
      await deleteAccount(deleteId);
      await load();
      setToast({ message: "Account deleted", kind: "success" });
    } catch {
      setToast({ message: "Could not delete the account.", kind: "error" });
    } finally {
      setDeleting(false);
      setDeleteId(null);
    }
  }

  if (checkingAuth) {
    return <p className="py-20 text-center text-gray-500">Loading…</p>;
  }

  const count = (s: Account["status"]) => accounts.filter((a) => a.status === s).length;
  const money = (a: Account) =>
    a.price ? `${Number(a.price).toLocaleString()} ${a.currency}` : "no price";

  return (
    <main className="mx-auto max-w-5xl px-4 py-8">
      <header className="mb-6 flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="klogo">K</span>
            <div className="min-w-0 leading-tight">
              <span className="kbrand block text-xl font-extrabold">K-Era MLBB</span>
              <span className="block text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-400">
                MLBB AI Account Automation for Sellers
              </span>
            </div>
          </div>
          <p className="mt-1 text-sm text-slate-500">
            Hi{user ? `, ${user.username}` : ""} — upload screenshots, generate, edit, and sell.
          </p>
        </div>
        <button onClick={logout} className="kbtn-ghost">
          Log out
        </button>
      </header>

      {/* Main action */}
      <Link
        href="/dashboard/new"
        className="kbtn-primary mb-6 w-full !py-4 text-base"
      >
        <span className="text-xl leading-none">＋</span> New account from screenshots
      </Link>

      {/* Summary */}
      <div className="mb-6 grid grid-cols-3 gap-3">
        <SummaryCard label="Available" value={count("Available")} color="text-green-600" />
        <SummaryCard label="Reserved" value={count("Reserved")} color="text-yellow-600" />
        <SummaryCard label="Sold" value={count("Sold")} color="text-gray-500" />
      </div>

      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-800">
          Your accounts ({accounts.length})
        </h2>
        <button
          onClick={load}
          className="rounded border border-gray-300 bg-white px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-100"
        >
          Refresh
        </button>
      </div>

      {loading && <p className="py-6 text-center text-gray-500">Loading…</p>}
      {error && (
        <p className="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</p>
      )}
      {!loading && !error && accounts.length === 0 && (
        <p className="rounded-lg border border-dashed border-gray-300 bg-white p-8 text-center text-gray-500">
          No accounts yet. Click <strong>New account from screenshots</strong> above to add one.
        </p>
      )}

      {!loading && !error && accounts.length > 0 && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {accounts.map((a) => (
            <div key={a.id} className="kcard p-4">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <h3 className="truncate font-semibold text-gray-900">
                    {a.title ?? `Account #${a.id}`}
                  </h3>
                  <p className="truncate text-xs text-gray-500">
                    {a.collector_level ?? "—"}
                  </p>
                </div>
                <span
                  className={`shrink-0 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${statusColor[a.status]}`}
                >
                  {a.status}
                </span>
              </div>

              <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-1 text-sm text-gray-600">
                <div>
                  Rank: <span className="text-gray-900">{a.rank ?? "—"}</span>
                  {a.highest_rank ? ` (peak ${a.highest_rank})` : ""}
                </div>
                <div>
                  Skins:{" "}
                  <span className="text-gray-900">
                    {a.skin_count ?? 0}
                    {a.total_skins ? `/${a.total_skins}` : ""}
                  </span>
                </div>
                <div>
                  CP: <span className="text-gray-900">{a.collection_points ?? "—"}</span>
                </div>
                <div>
                  Price: <span className="font-medium text-gray-900">{money(a)}</span>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-2">
                <Link
                  href={`/dashboard/accounts/${a.id}`}
                  className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-500"
                >
                  Edit
                </Link>
                <select
                  value={a.status}
                  disabled={busyId === a.id}
                  onChange={(e) => setStatus(a.id, e.target.value as Account["status"])}
                  className="rounded-lg border border-gray-300 px-2 py-1.5 text-xs text-gray-700"
                >
                  {STATUSES.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
                <button
                  disabled
                  title="Coming soon"
                  className="inline-flex cursor-not-allowed items-center gap-1 rounded-lg border border-gray-200 bg-gray-50 px-3 py-1.5 text-xs text-gray-400"
                >
                  Publish to Telegram
                  <span className="rounded bg-gray-200 px-1 text-[10px] text-gray-500">soon</span>
                </button>
                <button
                  onClick={() => setDeleteId(a.id)}
                  className="ml-auto rounded-lg border border-red-200 px-3 py-1.5 text-xs font-medium text-red-600 hover:bg-red-50"
                >
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={deleteId != null}
        title="Delete account?"
        message="This permanently removes the account and all its skins, recall effects, and screenshots. This can't be undone."
        confirmLabel="Delete"
        danger
        busy={deleting}
        onConfirm={handleDelete}
        onCancel={() => setDeleteId(null)}
      />
      <Toast message={toast?.message ?? null} kind={toast?.kind} onDone={() => setToast(null)} />
    </main>
  );
}

function SummaryCard({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className="kcard p-4 text-center">
      <div className={`text-2xl font-bold ${color}`}>{value}</div>
      <div className="text-xs text-slate-500">{label}</div>
    </div>
  );
}
