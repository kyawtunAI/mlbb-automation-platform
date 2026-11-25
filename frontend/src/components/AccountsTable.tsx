"use client";

/**
 * AccountsTable.tsx
 * -----------------
 * Shows all accounts in a table and lets the seller change each
 * account's status with buttons (Available / Reserved / Sold).
 */

import { useState } from "react";
import Link from "next/link";
import { Account, updateStatus } from "@/lib/api";
import Toast from "@/components/Toast";

const STATUSES: Account["status"][] = ["Available", "Reserved", "Sold"];

// Colors for each status badge.
const statusColor: Record<Account["status"], string> = {
  Available: "bg-green-100 text-green-800 border-green-300",
  Reserved: "bg-yellow-100 text-yellow-800 border-yellow-300",
  Sold: "bg-gray-200 text-gray-700 border-gray-300",
};

export default function AccountsTable({
  accounts,
  onChanged,
}: {
  accounts: Account[];
  onChanged: () => void;
}) {
  const [busyId, setBusyId] = useState<number | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  async function setStatus(id: number, status: Account["status"]) {
    setBusyId(id);
    try {
      await updateStatus(id, status);
      onChanged();
    } catch {
      setToast("Could not update status. Is the API running?");
    } finally {
      setBusyId(null);
    }
  }

  if (accounts.length === 0) {
    return (
      <p className="text-gray-500 py-6 text-center">
        No accounts yet. Add one using the form above.
      </p>
    );
  }

  return (
    <>
    <div className="overflow-x-auto rounded-lg border border-gray-200 bg-white">
      <table className="w-full text-left text-sm">
        <thead className="bg-gray-50 text-gray-600">
          <tr>
            <th className="px-4 py-3">ID</th>
            <th className="px-4 py-3">Title</th>
            <th className="px-4 py-3">Rank</th>
            <th className="px-4 py-3">Level</th>
            <th className="px-4 py-3">Skins</th>
            <th className="px-4 py-3">Price</th>
            <th className="px-4 py-3">Status</th>
            <th className="px-4 py-3">Change status</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100 text-gray-800">
          {accounts.map((a) => (
            <tr key={a.id} className="hover:bg-gray-50">
              <td className="px-4 py-3 text-gray-400">#{a.id}</td>
              <td className="px-4 py-3 font-medium">
                <Link
                  href={`/dashboard/accounts/${a.id}`}
                  className="text-blue-600 hover:underline"
                >
                  {a.title ?? "—"}
                </Link>
              </td>
              <td className="px-4 py-3">{a.rank ?? "—"}</td>
              <td className="px-4 py-3">{a.level ?? "—"}</td>
              <td className="px-4 py-3">{a.skin_count ?? 0}</td>
              <td className="px-4 py-3">
                {a.price ? `${Number(a.price).toLocaleString()} ${a.currency}` : "—"}
              </td>
              <td className="px-4 py-3">
                <span
                  className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-semibold ${statusColor[a.status]}`}
                >
                  {a.status}
                </span>
              </td>
              <td className="px-4 py-3">
                <div className="flex gap-1">
                  {STATUSES.map((s) => (
                    <button
                      key={s}
                      disabled={busyId === a.id || a.status === s}
                      onClick={() => setStatus(a.id, s)}
                      className={`rounded border px-2 py-1 text-xs transition
                        ${
                          a.status === s
                            ? "cursor-default border-gray-200 bg-gray-100 text-gray-400"
                            : "border-gray-300 bg-white text-gray-700 hover:bg-gray-100"
                        }`}
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
    <Toast message={toast} kind="error" onDone={() => setToast(null)} />
    </>
  );
}
