"use client";

/**
 * dashboard/skin-library/page.tsx
 * -------------------------------
 * The reference skin library (Phase 6, step 6.7).
 *
 * This is how the AI's "memory" grows: upload a picture of a known skin
 * and give it a name. The backend makes its fingerprint and saves it.
 * No code change and no retraining — just add more skins over time.
 */

import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import {
  SkinLibraryItem,
  getSkinLibrary,
  addReferenceSkin,
} from "@/lib/api";
import { getToken } from "@/lib/auth";

const RARITIES = ["Elite", "Special", "Epic", "Legend", "Collector", "Starlight"];

function SkinLibraryInner() {
  const router = useRouter();

  const [checkingAuth, setCheckingAuth] = useState(true);
  const [items, setItems] = useState<SkinLibraryItem[]>([]);
  const [skinName, setSkinName] = useState("");
  const [heroName, setHeroName] = useState("");
  const [rarity, setRarity] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [okMsg, setOkMsg] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!getToken()) router.replace("/login");
    else setCheckingAuth(false);
  }, [router]);

  const load = useCallback(async () => {
    try {
      setItems(await getSkinLibrary());
    } catch {
      setError("Could not load the skin library. Is the API running?");
    }
  }, []);

  useEffect(() => {
    if (!checkingAuth) load();
  }, [checkingAuth, load]);

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    if (!file || !skinName.trim()) {
      setError("Please choose an image and type the skin name.");
      return;
    }
    setSaving(true);
    setError(null);
    setOkMsg(null);
    try {
      await addReferenceSkin(file, skinName.trim(), heroName.trim(), rarity);
      setOkMsg(`Added "${skinName.trim()}" to the library.`);
      setSkinName("");
      setHeroName("");
      setRarity("");
      setFile(null);
      if (fileRef.current) fileRef.current.value = "";
      await load();
    } catch {
      setError("Could not add this skin. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  if (checkingAuth) {
    return <p className="py-20 text-center text-gray-500">Loading…</p>;
  }

  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      <Link href="/dashboard" className="text-sm text-blue-600 hover:underline">
        ← Back to dashboard
      </Link>

      <h1 className="mt-4 text-2xl font-bold text-gray-900">Skin library</h1>
      <p className="mt-1 text-sm text-gray-600">
        Add known skins here so the AI can recognise them. Upload a clear
        picture of one skin and give it a name. The library grows with no code
        changes and no retraining.
      </p>

      {error && (
        <p className="mt-4 rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}
      {okMsg && (
        <p className="mt-4 rounded border border-green-200 bg-green-50 p-3 text-sm text-green-700">
          {okMsg}
        </p>
      )}

      {/* Add form */}
      <form
        onSubmit={handleAdd}
        className="mt-6 rounded-lg border border-gray-200 bg-white p-5"
      >
        <h2 className="mb-4 text-lg font-semibold text-gray-800">
          Add a new skin
        </h2>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <label className="text-sm">
            <span className="mb-1 block font-medium text-gray-700">
              Skin name *
            </span>
            <input
              value={skinName}
              onChange={(e) => setSkinName(e.target.value)}
              placeholder="e.g. Lightborn Granger"
              className="w-full rounded border border-gray-300 px-3 py-2"
            />
          </label>
          <label className="text-sm">
            <span className="mb-1 block font-medium text-gray-700">Hero</span>
            <input
              value={heroName}
              onChange={(e) => setHeroName(e.target.value)}
              placeholder="e.g. Granger"
              className="w-full rounded border border-gray-300 px-3 py-2"
            />
          </label>
          <label className="text-sm">
            <span className="mb-1 block font-medium text-gray-700">Rarity</span>
            <select
              value={rarity}
              onChange={(e) => setRarity(e.target.value)}
              className="w-full rounded border border-gray-300 px-3 py-2"
            >
              <option value="">— choose —</option>
              {RARITIES.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            <span className="mb-1 block font-medium text-gray-700">
              Skin image *
            </span>
            <input
              ref={fileRef}
              type="file"
              accept="image/*"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="block w-full text-sm text-gray-700 file:mr-3 file:rounded file:border-0 file:bg-blue-600 file:px-4 file:py-2 file:text-sm file:font-semibold file:text-white hover:file:bg-blue-700"
            />
          </label>
        </div>

        <button
          type="submit"
          disabled={saving}
          className="mt-4 rounded bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
        >
          {saving ? "Adding…" : "Add to library"}
        </button>
      </form>

      {/* Library list */}
      <h2 className="mt-8 mb-3 text-lg font-semibold text-gray-800">
        Known skins ({items.length})
      </h2>
      {items.length === 0 ? (
        <p className="text-gray-500">
          The library is empty. Add your first skin above.
        </p>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-gray-200 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="bg-gray-50 text-gray-600">
              <tr>
                <th className="px-4 py-3">Skin</th>
                <th className="px-4 py-3">Hero</th>
                <th className="px-4 py-3">Rarity</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100 text-gray-800">
              {items.map((s) => (
                <tr key={s.id}>
                  <td className="px-4 py-3 font-medium">{s.skin_name}</td>
                  <td className="px-4 py-3">{s.hero_name ?? "—"}</td>
                  <td className="px-4 py-3">{s.rarity ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}

export default function SkinLibraryPage() {
  return (
    <Suspense
      fallback={<p className="py-20 text-center text-gray-500">Loading…</p>}
    >
      <SkinLibraryInner />
    </Suspense>
  );
}
