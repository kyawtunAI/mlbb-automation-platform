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
const statusPill: Record<Account["status"], string> = {
  Available: "kpill kpill-available",
  Reserved: "kpill kpill-reserved",
  Sold: "kpill kpill-sold",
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
    return <p className="py-20 text-center kmuted">Loading…</p>;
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
          <p className="mt-1 text-sm kmuted">
            Hi{user ? `, ${user.username}` : ""} — upload screenshots, generate, edit, and sell.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link href="/dashboard/settings" className="kbtn-ghost">
            Settings
          </Link>
          <button onClick={logout} className="kbtn-ghost">
            Log out
          </button>
        </div>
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
        <SummaryCard label="Available" value={count("Available")} color="text-yellow-400" />
        <SummaryCard label="Reserved" value={count("Reserved")} color="text-orange-400" />
        <SummaryCard label="Sold" value={count("Sold")} color="text-zinc-400" />
      </div>

      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-white">
          Your accounts ({accounts.length})
        </h2>
        <button onClick={load} className="kbtn-ghost !px-3 !py-1.5 text-sm">
          Refresh
        </button>
      </div>

      {loading && <p className="py-6 text-center kmuted">Loading…</p>}
      {error && (
        <p className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-300">{error}</p>
      )}
      {!loading && !error && accounts.length === 0 && (
        <p className="rounded-xl border border-dashed border-white/15 bg-white/[0.03] p-8 text-center kmuted">
          No accounts yet. Click <strong className="text-white">New account from screenshots</strong> above to add one.
        </p>
      )}

      {!loading && !error && accounts.length > 0 && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {accounts.map((a) => (
            <div key={a.id} className="kcard p-4 transition hover:border-white/20">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <h3 className="truncate font-semibold text-white">
                    {a.title ?? `Account #${a.id}`}
                  </h3>
                  <p className="truncate text-xs kfaint">
                    {a.collector_level ?? "—"}
                  </p>
                </div>
                <span className={`shrink-0 ${statusPill[a.status]}`}>
                  {a.status}
                </span>
              </div>

              <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-1 text-sm kmuted">
                <div>
                  Rank: <span className="text-slate-100">{a.rank ?? "—"}</span>
                  {a.highest_rank ? ` (peak ${a.highest_rank})` : ""}
                </div>
                <div>
                  Skins:{" "}
                  <span className="text-slate-100">
                    {a.skin_count ?? 0}
                    {a.total_skins ? `/${a.total_skins}` : ""}
                  </span>
                </div>
                <div>
                  CP: <span className="text-slate-100">{a.collection_points ?? "—"}</span>
                </div>
                <div>
                  Price: <span className="font-medium text-yellow-300">{money(a)}</span>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-2">
                <Link
                  href={`/dashboard/accounts/${a.id}`}
                  className="kbtn-primary !px-3 !py-1.5 text-xs"
                >
                  Edit
                </Link>
                <select
                  value={a.status}
                  disabled={busyId === a.id}
                  onChange={(e) => setStatus(a.id, e.target.value as Account["status"])}
                  className="kinput !w-auto !px-2 !py-1.5 text-xs"
                >
                  {STATUSES.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => setDeleteId(a.id)}
                  className="kbtn-danger ml-auto !px-3 !py-1.5 text-xs"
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
      <div className="text-xs kmuted">{label}</div>
    </div>
  );
}
