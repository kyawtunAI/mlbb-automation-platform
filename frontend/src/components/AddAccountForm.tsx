"use client";

/**
 * AddAccountForm.tsx
 * ------------------
 * A simple form to add a new MLBB account to the database.
 * When saved, it calls onAdded() so the table refreshes.
 */

import { useState } from "react";
import { createAccount, NewAccount } from "@/lib/api";

const RANKS = [
  "Warrior",
  "Elite",
  "Master",
  "Grandmaster",
  "Epic",
  "Legend",
  "Mythic",
  "Mythical Glory",
];

const emptyForm: NewAccount = { currency: "MMK", status: "Available" };

export default function AddAccountForm({ onAdded }: { onAdded: () => void }) {
  const [form, setForm] = useState<NewAccount>(emptyForm);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function update<K extends keyof NewAccount>(key: K, value: NewAccount[K]) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  // Turn a text input into a number (or undefined if empty).
  function num(value: string): number | undefined {
    if (value.trim() === "") return undefined;
    return Number(value);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await createAccount(form);
      setForm(emptyForm);
      onAdded();
    } catch {
      setError("Could not save. Make sure the backend API is running on port 8000.");
    } finally {
      setSaving(false);
    }
  }

  const inputClass =
    "w-full rounded border border-gray-300 px-3 py-2 text-sm text-gray-800 focus:border-blue-500 focus:outline-none";
  const labelClass = "mb-1 block text-xs font-medium text-gray-600";

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-lg border border-gray-200 bg-white p-5"
    >
      <h2 className="mb-4 text-lg font-semibold text-gray-800">Add new account</h2>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div className="sm:col-span-2 lg:col-span-3">
          <label className={labelClass}>Title</label>
          <input
            className={inputClass}
            placeholder="e.g. Mythic account - 120 skins"
            value={form.title ?? ""}
            onChange={(e) => update("title", e.target.value)}
          />
        </div>

        <div className="sm:col-span-2 lg:col-span-3">
          <label className={labelClass}>Collector level</label>
          <input
            className={inputClass}
            placeholder="e.g. Exalted Collector III"
            value={form.collector_level ?? ""}
            onChange={(e) => update("collector_level", e.target.value || undefined)}
          />
        </div>

        <div>
          <label className={labelClass}>Rank (current)</label>
          <select
            className={inputClass}
            value={form.rank ?? ""}
            onChange={(e) => update("rank", e.target.value || undefined)}
          >
            <option value="">— choose —</option>
            {RANKS.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className={labelClass}>Highest rank</label>
          <select
            className={inputClass}
            value={form.highest_rank ?? ""}
            onChange={(e) => update("highest_rank", e.target.value || undefined)}
          >
            <option value="">— choose —</option>
            {RANKS.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className={labelClass}>Level</label>
          <input
            type="number"
            className={inputClass}
            value={form.level ?? ""}
            onChange={(e) => update("level", num(e.target.value))}
          />
        </div>

        <div>
          <label className={labelClass}>Skins owned</label>
          <input
            type="number"
            className={inputClass}
            value={form.skin_count ?? ""}
            onChange={(e) => update("skin_count", num(e.target.value))}
          />
        </div>

        <div>
          <label className={labelClass}>Total skins</label>
          <input
            type="number"
            className={inputClass}
            placeholder="e.g. 1165"
            value={form.total_skins ?? ""}
            onChange={(e) => update("total_skins", num(e.target.value))}
          />
        </div>

        <div>
          <label className={labelClass}>Collection points</label>
          <input
            type="number"
            className={inputClass}
            value={form.collection_points ?? ""}
            onChange={(e) => update("collection_points", num(e.target.value))}
          />
        </div>

        <div>
          <label className={labelClass}>Price (MMK)</label>
          <input
            type="number"
            className={inputClass}
            value={form.price ?? ""}
            onChange={(e) => update("price", num(e.target.value))}
          />
        </div>

        <div>
          <label className={labelClass}>Status</label>
          <select
            className={inputClass}
            value={form.status ?? "Available"}
            onChange={(e) =>
              update("status", e.target.value as NewAccount["status"])
            }
          >
            <option value="Available">Available</option>
            <option value="Reserved">Reserved</option>
            <option value="Sold">Sold</option>
          </select>
        </div>

        <div className="sm:col-span-2 lg:col-span-3">
          <label className={labelClass}>Notes</label>
          <textarea
            className={inputClass}
            rows={2}
            value={form.notes ?? ""}
            onChange={(e) => update("notes", e.target.value)}
          />
        </div>
      </div>

      {error && <p className="mt-3 text-sm text-red-600">{error}</p>}

      <button
        type="submit"
        disabled={saving}
        className="mt-4 rounded-md bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
      >
        {saving ? "Saving..." : "Add account"}
      </button>
    </form>
  );
}
