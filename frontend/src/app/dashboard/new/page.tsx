"use client";

/**
 * dashboard/new/page.tsx
 * ----------------------
 * Create an account from screenshots, step by step:
 *   1) Upload screenshots (a hidden draft is created on the first upload).
 *   2) Generate — the AI reads details, skins, and recall effects and
 *      auto-fills the review form below.
 *   3) Review & edit everything, then Save — only now does the account appear
 *      on the dashboard.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Account,
  AccountImage,
  SkinRead,
  RecallItem,
  createAccount,
  getImages,
  uploadImage,
  scanScreenshot,
  updateAccount,
  readSkins,
  readRecall,
  bulkAddSkins,
  bulkAddRecall,
  deleteAccount,
  fileUrl,
} from "@/lib/api";
import { getToken } from "@/lib/auth";
import Toast from "@/components/Toast";

export default function NewAccountPage() {
  const router = useRouter();
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [accountId, setAccountId] = useState<number | null>(null);
  const [images, setImages] = useState<AccountImage[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<{ done: number; total: number } | null>(null);
  const [generating, setGenerating] = useState(false);
  const [genStatus, setGenStatus] = useState("");
  const [generated, setGenerated] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  // Review form (auto-filled by Generate, fully editable).
  const [title, setTitle] = useState("");
  const [price, setPrice] = useState("");
  const [status, setStatus] = useState<Account["status"]>("Available");
  const [collector, setCollector] = useState("");
  const [rank, setRank] = useState("");
  const [highest, setHighest] = useState("");
  const [points, setPoints] = useState("");
  const [skinsOwned, setSkinsOwned] = useState("");
  const [total, setTotal] = useState("");
  const [notes, setNotes] = useState("");
  const [skins, setSkins] = useState<SkinRead[]>([]);
  const [recall, setRecall] = useState<RecallItem[]>([]);

  // Wipe everything back to a blank new-account page. Called when leaving (save
  // or cancel) so the NEXT account always starts fresh — no leftover draft,
  // screenshots, or generated info from the account we just finished.
  const resetForm = useCallback(() => {
    setAccountId(null);
    setImages([]);
    setUploading(false);
    setUploadProgress(null);
    setGenerating(false);
    setGenStatus("");
    setGenerated(false);
    setSaving(false);
    setError(null);
    setTitle("");
    setPrice("");
    setStatus("Available");
    setCollector("");
    setRank("");
    setHighest("");
    setPoints("");
    setSkinsOwned("");
    setTotal("");
    setNotes("");
    setSkins([]);
    setRecall([]);
    if (fileRef.current) fileRef.current.value = "";
  }, []);

  useEffect(() => {
    if (!getToken()) router.replace("/login");
    else setCheckingAuth(false);
  }, [router]);

  const refreshImages = useCallback(async (id: number) => {
    try {
      setImages(await getImages(id));
    } catch {
      /* ignore */
    }
  }, []);

  // Upload: create the draft lazily on the first file so nothing shows up on
  // the dashboard until the seller actually saves.
  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files ?? []);
    if (files.length === 0) return;
    setUploading(true);
    setError(null);
    try {
      let id = accountId;
      if (id == null) {
        const acc = await createAccount({ status: "Available", is_draft: true });
        id = acc.id;
        setAccountId(id);
      }
      setUploadProgress({ done: 0, total: files.length });
      let failed = 0;
      for (let i = 0; i < files.length; i++) {
        try {
          await uploadImage(id, files[i]);
        } catch {
          failed += 1;
        }
        setUploadProgress({ done: i + 1, total: files.length });
      }
      await refreshImages(id);
      if (failed > 0) setError(`${failed} of ${files.length} uploads failed.`);
    } catch {
      setError("Could not upload. Is the backend running?");
    } finally {
      setUploading(false);
      setUploadProgress(null);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  // Generate: read everything and auto-fill the review form (no save yet).
  async function handleGenerate() {
    if (accountId == null) return;
    setGenerating(true);
    setError(null);
    try {
      setGenStatus("Reading account details…");
      const d = await scanScreenshot(accountId);
      if (d.collector_level) setCollector(d.collector_level);
      if (d.rank) setRank(d.rank);
      if (d.highest_rank) setHighest(d.highest_rank);
      if (d.collection_points != null) setPoints(String(d.collection_points));
      if (d.skin_count != null) setSkinsOwned(String(d.skin_count));
      if (d.total_skins != null) setTotal(String(d.total_skins));
      if (d.collector_level && !title) setTitle(d.collector_level);

      setGenStatus("Reading skins…");
      const s = await readSkins(accountId);
      setSkins(s);

      setGenStatus("Reading recall effects…");
      const r = await readRecall(accountId);
      setRecall(r);

      setGenStatus(`Done — found ${s.length} skins and ${r.length} recall effects. Review below.`);
      setGenerated(true);
    } catch {
      setError("Something went wrong while generating. You can still fill the form by hand.");
      setGenerated(true);
    } finally {
      setGenerating(false);
    }
  }

  // Save: finalize the account (is_draft = false) so it appears on the dashboard.
  async function handleSave() {
    if (accountId == null) return;
    setSaving(true);
    setError(null);
    try {
      await updateAccount(accountId, {
        title: title || undefined,
        price: price ? Number(price) : undefined,
        status,
        collector_level: collector || undefined,
        rank: rank || undefined,
        highest_rank: highest || undefined,
        collection_points: points ? Number(points) : undefined,
        skin_count: skinsOwned ? Number(skinsOwned) : undefined,
        total_skins: total ? Number(total) : undefined,
        notes: notes || undefined,
        is_draft: false,
      });
      if (skins.length) await bulkAddSkins(accountId, skins);
      if (recall.length) await bulkAddRecall(accountId, recall);
      resetForm();
      router.replace("/dashboard");
    } catch {
      setError("Could not save. Please try again.");
      setSaving(false);
    }
  }

  async function handleCancel() {
    if (accountId != null) {
      try {
        await deleteAccount(accountId);
      } catch {
        /* ignore */
      }
    }
    resetForm();
    router.replace("/dashboard");
  }

  if (checkingAuth) {
    return <p className="py-20 text-center kmuted">Loading…</p>;
  }

  const StepBadge = ({ n }: { n: number }) => (
    <span
      className="mr-2 inline-flex h-7 w-7 items-center justify-center rounded-full text-xs font-black"
      style={{ backgroundImage: "linear-gradient(135deg,#fde047,#f59e0b)", color: "#15160f" }}
    >
      {n}
    </span>
  );

  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="kbrand text-2xl font-extrabold">New account</h1>
        <button onClick={handleCancel} className="kbtn-ghost">
          Cancel
        </button>
      </div>

      {error && (
        <p className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-300">
          {error}
        </p>
      )}

      {/* Step 1 — Upload */}
      <div className="kcard mb-6 p-5">
        <h2 className="mb-1 flex items-center text-lg font-semibold text-white">
          <StepBadge n={1} /> Upload screenshots
        </h2>
        <p className="mb-3 text-sm kmuted">
          Pick the account&apos;s screenshots from your device — profile,
          collection (skins), recall pages. You can select <strong className="text-zinc-200">several at once</strong>.
        </p>
        <input
          ref={fileRef}
          type="file"
          accept="image/*"
          multiple
          disabled={uploading}
          onChange={handleUpload}
          className="block text-sm text-zinc-300 file:mr-3 file:rounded-lg file:border-0 file:bg-yellow-400 file:px-4 file:py-2 file:text-sm file:font-bold file:text-black hover:file:bg-yellow-300"
        />
        {uploading && (
          <p className="mt-2 text-sm kmuted">
            {uploadProgress ? `Uploading ${uploadProgress.done} of ${uploadProgress.total}…` : "Uploading…"}
          </p>
        )}
        {images.length > 0 && (
          <div className="mt-4 grid grid-cols-3 gap-2 sm:grid-cols-5">
            {images.map((img) => (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                key={img.id}
                src={fileUrl(img.file_path)}
                alt="screenshot"
                className="h-20 w-full rounded-lg border border-white/10 object-cover"
              />
            ))}
          </div>
        )}
      </div>

      {/* Step 2 — Generate */}
      <div className="kcard mb-6 p-5">
        <h2 className="mb-1 flex items-center text-lg font-semibold text-white">
          <StepBadge n={2} /> Generate
        </h2>
        <p className="mb-3 text-sm kmuted">
          The AI reads the <strong className="text-zinc-200">details</strong>, <strong className="text-zinc-200">owned skins</strong>, and{" "}
          <strong className="text-zinc-200">recall effects</strong> and fills the form below.
        </p>
        <button
          onClick={handleGenerate}
          disabled={generating || images.length === 0}
          className="kbtn-primary"
        >
          {generating ? "Generating…" : "Generate from screenshots"}
        </button>
        {images.length === 0 && (
          <p className="mt-2 text-sm kfaint">Upload at least one screenshot first.</p>
        )}
        {genStatus && (
          <p className={`mt-3 text-sm ${generated ? "font-medium text-emerald-300" : "kmuted"}`}>
            {genStatus}
          </p>
        )}
      </div>

      {/* Step 3 — Review & edit */}
      <div className="kcard p-5">
        <h2 className="mb-1 flex items-center text-lg font-semibold text-white">
          <StepBadge n={3} /> Review &amp; edit
        </h2>
        <p className="mb-4 text-sm kmuted">
          Everything the AI found is below — fix anything, set a price, then save.
        </p>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <label className="text-sm sm:col-span-2">
            <span className="klabel">Title</span>
            <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Exalted Collector — 348 skins" className="kinput" />
          </label>
          <label className="text-sm">
            <span className="klabel">Price (MMK)</span>
            <input type="number" value={price} onChange={(e) => setPrice(e.target.value)} className="kinput" />
          </label>
          <label className="text-sm">
            <span className="klabel">Status</span>
            <select value={status} onChange={(e) => setStatus(e.target.value as Account["status"])} className="kinput">
              <option value="Available">Available</option>
              <option value="Reserved">Reserved</option>
              <option value="Sold">Sold</option>
            </select>
          </label>
          <label className="text-sm">
            <span className="klabel">Collector level</span>
            <input value={collector} onChange={(e) => setCollector(e.target.value)} placeholder="e.g. Exalted Collector III" className="kinput" />
          </label>
          <label className="text-sm">
            <span className="klabel">Current rank</span>
            <input value={rank} onChange={(e) => setRank(e.target.value)} placeholder="e.g. Mythic 98" className="kinput" />
          </label>
          <label className="text-sm">
            <span className="klabel">Highest rank</span>
            <input value={highest} onChange={(e) => setHighest(e.target.value)} placeholder="e.g. Mythic 100" className="kinput" />
          </label>
          <label className="text-sm">
            <span className="klabel">Collection points</span>
            <input type="number" value={points} onChange={(e) => setPoints(e.target.value)} className="kinput" />
          </label>
          <label className="text-sm">
            <span className="klabel">Skins owned</span>
            <input type="number" value={skinsOwned} onChange={(e) => setSkinsOwned(e.target.value)} className="kinput" />
          </label>
          <label className="text-sm">
            <span className="klabel">Total skins</span>
            <input type="number" value={total} onChange={(e) => setTotal(e.target.value)} className="kinput" />
          </label>
          <label className="text-sm sm:col-span-2 lg:col-span-3">
            <span className="klabel">Notes</span>
            <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} className="kinput" />
          </label>
        </div>

        {/* Skins */}
        <div className="mt-5">
          <h3 className="mb-2 text-sm font-semibold text-zinc-200">Skins ({skins.length})</h3>
          {skins.length === 0 ? (
            <p className="text-sm kfaint">None found yet.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {skins.map((s, i) => (
                <span key={`${s.skin_name}-${i}`} className="inline-flex items-center gap-1 rounded-full border border-white/12 bg-white/5 px-3 py-1 text-xs text-zinc-100">
                  {s.skin_name}
                  <button
                    onClick={() => setSkins(skins.filter((_, j) => j !== i))}
                    className="ml-1 text-zinc-400 hover:text-rose-400"
                    aria-label="remove"
                  >
                    ×
                  </button>
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Recall */}
        <div className="mt-5">
          <h3 className="mb-2 text-sm font-semibold text-zinc-200">Recall effects ({recall.length})</h3>
          {recall.length === 0 ? (
            <p className="text-sm kfaint">None found yet.</p>
          ) : (
            <div className="grid grid-cols-3 gap-3 sm:grid-cols-5">
              {recall.map((r, i) => (
                <div key={`${r.effect_name}-${i}`} className="relative flex flex-col items-center rounded-xl border border-white/10 bg-white/[0.03] p-2 text-center">
                  <button
                    onClick={() => setRecall(recall.filter((_, j) => j !== i))}
                    className="absolute right-1 top-1 flex h-5 w-5 items-center justify-center rounded-full bg-zinc-900/80 text-zinc-400 ring-1 ring-white/15 shadow hover:text-rose-400"
                    aria-label="remove"
                  >
                    ×
                  </button>
                  {r.image_url ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={fileUrl(r.image_url)} alt={r.effect_name} className="mb-1 h-16 w-16 rounded-lg object-cover" />
                  ) : null}
                  <span className="text-[11px] font-medium text-zinc-100">{r.effect_name}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="mt-6 flex items-center gap-3">
          <button onClick={handleSave} disabled={saving || accountId == null} className="kbtn-primary">
            {saving ? "Saving…" : "Save account"}
          </button>
          <button onClick={handleCancel} className="kbtn-ghost">
            Cancel
          </button>
        </div>
      </div>

      <Toast message={toast} onDone={() => setToast(null)} />
    </main>
  );
}
