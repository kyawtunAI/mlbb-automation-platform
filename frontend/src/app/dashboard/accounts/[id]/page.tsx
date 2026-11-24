"use client";

/**
 * dashboard/accounts/[id]/page.tsx
 * --------------------------------
 * Account detail page. Shows one account's info, lets the seller
 * upload screenshots, read details from a screenshot with AI (OCR),
 * and shows all uploaded screenshots.
 */

import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  Account,
  AccountImage,
  OcrResult,
  SkinMatch,
  AccountSkin,
  getAccount,
  getImages,
  uploadImage,
  scanScreenshot,
  updateAccount,
  detectSkins,
  getAccountSkins,
  confirmSkin,
  fileUrl,
} from "@/lib/api";
import { getToken } from "@/lib/auth";

// The ranks the seller can pick from (same list the AI knows).
const RANKS = [
  "Warrior",
  "Elite",
  "Master",
  "Grandmaster",
  "Epic",
  "Legend",
  "Mythic",
  "Mythical Honor",
  "Mythical Glory",
  "Mythical Immortal",
];

// The page is wrapped in <Suspense> below. This inner component does the
// real work and is allowed to use useParams() (which needs runtime data).
function AccountDetailInner() {
  const params = useParams();
  const router = useRouter();
  const id = Number(params.id);

  const [checkingAuth, setCheckingAuth] = useState(true);
  const [account, setAccount] = useState<Account | null>(null);
  const [images, setImages] = useState<AccountImage[]>([]);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // ---- OCR (read screenshot with AI) state ----
  const [scanning, setScanning] = useState(false);
  const [suggestion, setSuggestion] = useState<OcrResult | null>(null);
  const [draftLevel, setDraftLevel] = useState("");
  const [draftRank, setDraftRank] = useState("");
  const [draftPoints, setDraftPoints] = useState("");
  const [applying, setApplying] = useState(false);
  const [applied, setApplied] = useState(false);
  const [showRaw, setShowRaw] = useState(false);

  // ---- Skin detection (AI) state ----
  const [detecting, setDetecting] = useState(false);
  const [skinMatches, setSkinMatches] = useState<SkinMatch[] | null>(null);
  const [skins, setSkins] = useState<AccountSkin[]>([]);
  const [savingSkin, setSavingSkin] = useState<string | null>(null);

  // Require login.
  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
    } else {
      setCheckingAuth(false);
    }
  }, [router]);

  // Load the account and its images.
  const load = useCallback(async () => {
    setError(null);
    try {
      const [acc, imgs, acctSkins] = await Promise.all([
        getAccount(id),
        getImages(id),
        getAccountSkins(id),
      ]);
      setAccount(acc);
      setImages(imgs);
      setSkins(acctSkins);
    } catch {
      setError("Could not load this account. Is the API running?");
    }
  }, [id]);

  useEffect(() => {
    if (!checkingAuth) load();
  }, [checkingAuth, load]);

  // When the seller picks a file, upload it.
  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      await uploadImage(id, file);
      await load(); // refresh the gallery
    } catch {
      setError("Upload failed. Please try again.");
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = ""; // reset picker
    }
  }

  // Ask the AI to read the newest screenshot.
  async function handleScan() {
    setScanning(true);
    setError(null);
    setApplied(false);
    try {
      const result = await scanScreenshot(id);
      setSuggestion(result);
      // Pre-fill the editable boxes with the AI's guesses.
      setDraftLevel(result.level != null ? String(result.level) : "");
      setDraftRank(result.rank ?? "");
      setDraftPoints(
        result.collection_points != null ? String(result.collection_points) : "",
      );
    } catch {
      setError(
        "Could not read the screenshot. Upload a clear screenshot first, then try again.",
      );
    } finally {
      setScanning(false);
    }
  }

  // Save the (possibly corrected) values onto the account.
  async function handleApply() {
    setApplying(true);
    setError(null);
    try {
      await updateAccount(id, {
        level: draftLevel ? Number(draftLevel) : undefined,
        rank: draftRank || undefined,
        collection_points: draftPoints ? Number(draftPoints) : undefined,
      });
      await load();
      setApplied(true);
      setSuggestion(null); // hide the suggestion box after applying
    } catch {
      setError("Could not save the details. Please try again.");
    } finally {
      setApplying(false);
    }
  }

  // Ask the AI which skins the newest screenshot shows.
  async function handleDetect() {
    setDetecting(true);
    setError(null);
    setSkinMatches(null);
    try {
      const result = await detectSkins(id);
      setSkinMatches(result.matches);
    } catch {
      setError(
        "Could not detect skins. Upload a skin screenshot first, and add some skins to the library.",
      );
    } finally {
      setDetecting(false);
    }
  }

  // Save a skin the seller picked as correct.
  async function handleConfirmSkin(match: SkinMatch) {
    setSavingSkin(match.skin_name);
    setError(null);
    try {
      await confirmSkin(id, {
        skin_name: match.skin_name,
        hero_name: match.hero_name,
        rarity: match.rarity,
      });
      await load(); // refresh the confirmed-skins list
    } catch {
      setError("Could not save that skin. Please try again.");
    } finally {
      setSavingSkin(null);
    }
  }

  if (checkingAuth) {
    return <p className="py-20 text-center text-gray-500">Loading…</p>;
  }

  return (
    <main className="mx-auto max-w-4xl px-4 py-8">
      <Link href="/dashboard" className="text-sm text-blue-600 hover:underline">
        ← Back to dashboard
      </Link>

      {error && (
        <p className="mt-4 rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {account && (
        <>
          <header className="mt-4 mb-6">
            <h1 className="text-2xl font-bold text-gray-900">
              {account.title ?? `Account #${account.id}`}
            </h1>
            <p className="mt-1 text-sm text-gray-500">
              {account.rank ?? "—"} · Level {account.level ?? "—"} ·{" "}
              {account.collection_points ?? 0} CP · {account.skin_count ?? 0}{" "}
              skins ·{" "}
              {account.price
                ? `${Number(account.price).toLocaleString()} ${account.currency}`
                : "no price"}{" "}
              · <span className="font-medium">{account.status}</span>
            </p>
          </header>

          {/* Upload */}
          <div className="mb-6 rounded-lg border border-gray-200 bg-white p-5">
            <h2 className="mb-3 text-lg font-semibold text-gray-800">
              Upload screenshots
            </h2>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={handleFileChange}
              disabled={uploading}
              className="block text-sm text-gray-700 file:mr-3 file:rounded file:border-0 file:bg-blue-600 file:px-4 file:py-2 file:text-sm file:font-semibold file:text-white hover:file:bg-blue-700"
            />
            {uploading && (
              <p className="mt-2 text-sm text-gray-500">Uploading…</p>
            )}
          </div>

          {/* Read details with AI (OCR) */}
          <div className="mb-6 rounded-lg border border-purple-200 bg-purple-50 p-5">
            <h2 className="mb-1 text-lg font-semibold text-gray-800">
              🤖 Read details from screenshot (AI)
            </h2>
            <p className="mb-3 text-sm text-gray-600">
              The AI reads your newest screenshot and fills in the level, rank,
              and collection points. You can fix anything before saving.
            </p>
            <button
              onClick={handleScan}
              disabled={scanning || images.length === 0}
              className="rounded bg-purple-600 px-4 py-2 text-sm font-semibold text-white hover:bg-purple-700 disabled:opacity-50"
            >
              {scanning ? "Reading…" : "Read newest screenshot"}
            </button>
            {images.length === 0 && (
              <p className="mt-2 text-sm text-gray-500">
                Upload a screenshot first.
              </p>
            )}
            {applied && (
              <p className="mt-2 text-sm font-medium text-green-700">
                ✓ Saved to the account.
              </p>
            )}

            {/* Editable suggestion box */}
            {suggestion && (
              <div className="mt-4 rounded-lg border border-gray-200 bg-white p-4">
                <p className="mb-3 text-sm text-gray-600">
                  Here is what the AI read. Correct anything, then click{" "}
                  <strong>Save to account</strong>.
                </p>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <label className="text-sm">
                    <span className="mb-1 block font-medium text-gray-700">
                      Level
                    </span>
                    <input
                      type="number"
                      value={draftLevel}
                      onChange={(e) => setDraftLevel(e.target.value)}
                      placeholder="not found"
                      className="w-full rounded border border-gray-300 px-3 py-2"
                    />
                  </label>
                  <label className="text-sm">
                    <span className="mb-1 block font-medium text-gray-700">
                      Rank
                    </span>
                    <select
                      value={draftRank}
                      onChange={(e) => setDraftRank(e.target.value)}
                      className="w-full rounded border border-gray-300 px-3 py-2"
                    >
                      <option value="">— choose —</option>
                      {RANKS.map((r) => (
                        <option key={r} value={r}>
                          {r}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="text-sm">
                    <span className="mb-1 block font-medium text-gray-700">
                      Collection points
                    </span>
                    <input
                      type="number"
                      value={draftPoints}
                      onChange={(e) => setDraftPoints(e.target.value)}
                      placeholder="not found"
                      className="w-full rounded border border-gray-300 px-3 py-2"
                    />
                  </label>
                </div>

                <div className="mt-4 flex items-center gap-3">
                  <button
                    onClick={handleApply}
                    disabled={applying}
                    className="rounded bg-green-600 px-4 py-2 text-sm font-semibold text-white hover:bg-green-700 disabled:opacity-50"
                  >
                    {applying ? "Saving…" : "Save to account"}
                  </button>
                  <button
                    onClick={() => setSuggestion(null)}
                    className="rounded border border-gray-300 px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                  >
                    Cancel
                  </button>
                </div>

                {/* Raw text the AI read (for checking) */}
                <button
                  onClick={() => setShowRaw((v) => !v)}
                  className="mt-3 text-xs text-gray-500 underline"
                >
                  {showRaw ? "Hide" : "Show"} all text the AI read
                </button>
                {showRaw && (
                  <pre className="mt-2 max-h-40 overflow-auto rounded bg-gray-50 p-3 text-xs whitespace-pre-wrap text-gray-600">
                    {suggestion.raw_text || "(no text found)"}
                  </pre>
                )}
              </div>
            )}
          </div>

          {/* Detect skins with AI */}
          <div className="mb-6 rounded-lg border border-blue-200 bg-blue-50 p-5">
            <h2 className="mb-1 text-lg font-semibold text-gray-800">
              🎨 Detect skins from screenshot (AI)
            </h2>
            <p className="mb-3 text-sm text-gray-600">
              The AI compares your newest screenshot to the skin library and
              shows the closest matches. Pick the correct one to add it.
            </p>
            <button
              onClick={handleDetect}
              disabled={detecting || images.length === 0}
              className="rounded bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              {detecting ? "Looking…" : "Detect skins"}
            </button>

            {skinMatches && skinMatches.length === 0 && (
              <p className="mt-3 text-sm text-gray-600">
                No matches. The skin library is empty — add skins on the{" "}
                <Link
                  href="/dashboard/skin-library"
                  className="text-blue-600 underline"
                >
                  Skin library
                </Link>{" "}
                page first.
              </p>
            )}

            {skinMatches && skinMatches.length > 0 && (
              <ul className="mt-4 space-y-2">
                {skinMatches.map((m, i) => (
                  <li
                    key={`${m.skin_name}-${i}`}
                    className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-3"
                  >
                    <div>
                      <span className="font-medium text-gray-900">
                        {m.skin_name}
                      </span>
                      <span className="ml-2 text-sm text-gray-500">
                        {m.hero_name ?? ""} {m.rarity ? `· ${m.rarity}` : ""}
                      </span>
                      <span className="ml-2 text-xs font-medium text-blue-700">
                        {Math.round(m.score * 100)}% match
                      </span>
                    </div>
                    <button
                      onClick={() => handleConfirmSkin(m)}
                      disabled={savingSkin === m.skin_name}
                      className="rounded bg-green-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-green-700 disabled:opacity-50"
                    >
                      {savingSkin === m.skin_name ? "Saving…" : "This one ✓"}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* Confirmed skins */}
          <div className="mb-6">
            <h2 className="mb-3 text-lg font-semibold text-gray-800">
              Confirmed skins ({skins.length})
            </h2>
            {skins.length === 0 ? (
              <p className="text-gray-500">
                No skins confirmed yet. Detect skins above and pick the correct
                ones.
              </p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {skins.map((s) => (
                  <span
                    key={s.id}
                    className="inline-flex items-center gap-1 rounded-full border border-green-300 bg-green-100 px-3 py-1 text-sm text-green-800"
                  >
                    {s.skin_name}
                    {s.rarity ? (
                      <span className="text-xs text-green-600">· {s.rarity}</span>
                    ) : null}
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Gallery */}
          <h2 className="mb-3 text-lg font-semibold text-gray-800">
            Screenshots ({images.length})
          </h2>
          {images.length === 0 ? (
            <p className="text-gray-500">No screenshots uploaded yet.</p>
          ) : (
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4">
              {images.map((img) => (
                <a
                  key={img.id}
                  href={fileUrl(img.file_path)}
                  target="_blank"
                  rel="noreferrer"
                  className="block overflow-hidden rounded-lg border border-gray-200 bg-gray-50"
                >
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={fileUrl(img.file_path)}
                    alt="account screenshot"
                    className="h-32 w-full object-cover"
                  />
                </a>
              ))}
            </div>
          )}
        </>
      )}
    </main>
  );
}

// Default export: wrap the page in <Suspense> so Next.js 16 can prerender it
// cleanly even though the inner component reads the URL at runtime.
export default function AccountDetailPage() {
  return (
    <Suspense
      fallback={<p className="py-20 text-center text-gray-500">Loading…</p>}
    >
      <AccountDetailInner />
    </Suspense>
  );
}
