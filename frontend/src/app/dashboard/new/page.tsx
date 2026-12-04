"use client";

/**
 * dashboard/new/page.tsx
 * ----------------------
 * The step-by-step "new account" flow:
 *   1) Upload screenshots from your device.
 *   2) Click Generate — the AI reads the details, skins, and recall effects.
 *   3) Go to review & edit (the account page), where everything is editable.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  AccountImage,
  createAccount,
  getImages,
  uploadImage,
  scanScreenshot,
  updateAccount,
  readSkins,
  bulkAddSkins,
  readRecall,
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
  const [genStatus, setGenStatus] = useState<string>("");
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  // Create a draft account to attach the screenshots to.
  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    setCheckingAuth(false);
    let cancelled = false;
    createAccount({ status: "Available" })
      .then((acc) => {
        if (!cancelled) setAccountId(acc.id);
      })
      .catch(() => {
        if (!cancelled) setError("Could not start. Is the backend running?");
      });
    return () => {
      cancelled = true;
    };
  }, [router]);

  const refreshImages = useCallback(async () => {
    if (accountId == null) return;
    try {
      setImages(await getImages(accountId));
    } catch {
      /* ignore */
    }
  }, [accountId]);

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    if (accountId == null) return;
    const files = Array.from(e.target.files ?? []);
    if (files.length === 0) return;
    setUploading(true);
    setError(null);
    setUploadProgress({ done: 0, total: files.length });
    let failed = 0;
    for (let i = 0; i < files.length; i++) {
      try {
        await uploadImage(accountId, files[i]);
      } catch {
        failed += 1;
      }
      setUploadProgress({ done: i + 1, total: files.length });
    }
    await refreshImages();
    if (failed > 0) setError(`${failed} of ${files.length} uploads failed.`);
    setUploading(false);
    setUploadProgress(null);
    if (fileRef.current) fileRef.current.value = "";
  }

  // Run the three readers one after another and save their results.
  async function handleGenerate() {
    if (accountId == null) return;
    setGenerating(true);
    setDone(false);
    setError(null);
    try {
      setGenStatus("Reading account details…");
      const d = await scanScreenshot(accountId);
      await updateAccount(accountId, {
        collector_level: d.collector_level ?? undefined,
        rank: d.rank ?? undefined,
        highest_rank: d.highest_rank ?? undefined,
        collection_points: d.collection_points ?? undefined,
        skin_count: d.skin_count ?? undefined,
        total_skins: d.total_skins ?? undefined,
      });

      setGenStatus("Reading skins…");
      const skins = await readSkins(accountId);
      if (skins.length) await bulkAddSkins(accountId, skins);

      setGenStatus("Reading recall effects…");
      const recall = await readRecall(accountId);
      if (recall.length) await bulkAddRecall(accountId, recall);

      setGenStatus(`Done — found ${skins.length} skins and ${recall.length} recall effects.`);
      setDone(true);
    } catch {
      setError("Something went wrong while generating. You can still review and fix it.");
      setDone(true); // let them continue to the editor anyway
    } finally {
      setGenerating(false);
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
    router.replace("/dashboard");
  }

  if (checkingAuth) {
    return <p className="py-20 text-center text-gray-500">Loading…</p>;
  }

  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">New account</h1>
        <button
          onClick={handleCancel}
          className="rounded border border-gray-300 bg-white px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-100"
        >
          Cancel
        </button>
      </div>

      {error && (
        <p className="mb-4 rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {/* Step 1 — Upload */}
      <div className="mb-6 rounded-xl border border-gray-200 bg-white p-5">
        <h2 className="mb-1 text-lg font-semibold text-gray-800">
          <span className="mr-2 inline-flex h-6 w-6 items-center justify-center rounded-full bg-blue-600 text-xs text-white">
            1
          </span>
          Upload screenshots
        </h2>
        <p className="mb-3 text-sm text-gray-600">
          From your device, select the account&apos;s screenshots — profile, collection
          (skins), and recall pages. You can pick <strong>several at once</strong>.
        </p>
        <input
          ref={fileRef}
          type="file"
          accept="image/*"
          multiple
          disabled={uploading || accountId == null}
          onChange={handleUpload}
          className="block text-sm text-gray-700 file:mr-3 file:rounded file:border-0 file:bg-blue-600 file:px-4 file:py-2 file:text-sm file:font-semibold file:text-white hover:file:bg-blue-700"
        />
        {uploading && (
          <p className="mt-2 text-sm text-gray-500">
            {uploadProgress
              ? `Uploading ${uploadProgress.done} of ${uploadProgress.total}…`
              : "Uploading…"}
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
                className="h-20 w-full rounded border border-gray-200 object-cover"
              />
            ))}
          </div>
        )}
      </div>

      {/* Step 2 — Generate */}
      <div className="mb-6 rounded-xl border border-gray-200 bg-white p-5">
        <h2 className="mb-1 text-lg font-semibold text-gray-800">
          <span className="mr-2 inline-flex h-6 w-6 items-center justify-center rounded-full bg-blue-600 text-xs text-white">
            2
          </span>
          Generate
        </h2>
        <p className="mb-3 text-sm text-gray-600">
          The AI reads the <strong>details</strong>, <strong>owned skins</strong>, and{" "}
          <strong>recall effects</strong> from your screenshots.
        </p>
        <button
          onClick={handleGenerate}
          disabled={generating || images.length === 0}
          className="rounded-lg bg-purple-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-purple-700 disabled:opacity-50"
        >
          {generating ? "Generating…" : "Generate from screenshots"}
        </button>
        {images.length === 0 && (
          <p className="mt-2 text-sm text-gray-500">Upload at least one screenshot first.</p>
        )}
        {genStatus && (
          <p className={`mt-3 text-sm ${done ? "font-medium text-green-700" : "text-gray-600"}`}>
            {genStatus}
          </p>
        )}
      </div>

      {/* Step 3 — Review */}
      <div className="rounded-xl border border-gray-200 bg-white p-5">
        <h2 className="mb-1 text-lg font-semibold text-gray-800">
          <span className="mr-2 inline-flex h-6 w-6 items-center justify-center rounded-full bg-blue-600 text-xs text-white">
            3
          </span>
          Review &amp; edit
        </h2>
        <p className="mb-3 text-sm text-gray-600">
          Open the account to check and fix everything — price, title, skins, status.
        </p>
        <button
          onClick={() => accountId != null && router.push(`/dashboard/accounts/${accountId}`)}
          disabled={accountId == null}
          className="rounded-lg bg-green-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-green-700 disabled:opacity-50"
        >
          Review &amp; edit account →
        </button>
      </div>

      <Toast message={toast} onDone={() => setToast(null)} />
    </main>
  );
}
