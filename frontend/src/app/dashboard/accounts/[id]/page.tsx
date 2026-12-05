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
  AccountSkin,
  SkinRead,
  RecallItem,
  AccountRecall,
  getAccount,
  getImages,
  uploadImage,
  scanScreenshot,
  updateAccount,
  getAccountSkins,
  readSkins,
  bulkAddSkins,
  readRecall,
  getAccountRecall,
  bulkAddRecall,
  deleteImage,
  deleteAccount,
  fileUrl,
  Listing,
  generateListing,
  getListing,
  saveListing,
  publishListing,
} from "@/lib/api";
import { getToken } from "@/lib/auth";
import ConfirmDialog from "@/components/ConfirmDialog";
import Toast from "@/components/Toast";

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
  const [uploadProgress, setUploadProgress] = useState<{ done: number; total: number } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // ---- OCR (read screenshot with AI) state ----
  const [scanning, setScanning] = useState(false);
  const [suggestion, setSuggestion] = useState<OcrResult | null>(null);
  const [draftRank, setDraftRank] = useState("");
  const [draftHighest, setDraftHighest] = useState("");
  const [draftCollector, setDraftCollector] = useState("");
  const [draftPoints, setDraftPoints] = useState("");
  const [draftSkinsOwned, setDraftSkinsOwned] = useState("");
  const [draftTotal, setDraftTotal] = useState("");
  const [applying, setApplying] = useState(false);
  const [applied, setApplied] = useState(false);
  const [showRaw, setShowRaw] = useState(false);

  // Skins this account owns (filled by the OCR skin reader).
  const [skins, setSkins] = useState<AccountSkin[]>([]);

  // ---- Reading skins from a collection screenshot ----
  const [readingSkins, setReadingSkins] = useState(false);
  const [candidates, setCandidates] = useState<SkinRead[] | null>(null);
  const [checked, setChecked] = useState<boolean[]>([]);
  const [savingSkins, setSavingSkins] = useState(false);

  // ---- Editable account details ----
  const [editTitle, setEditTitle] = useState("");
  const [editPrice, setEditPrice] = useState("");
  const [editStatus, setEditStatus] = useState<Account["status"]>("Available");
  const [editCollector, setEditCollector] = useState("");
  const [editRank, setEditRank] = useState("");
  const [editHighest, setEditHighest] = useState("");
  const [editPoints, setEditPoints] = useState("");
  const [editSkinsOwned, setEditSkinsOwned] = useState("");
  const [editTotal, setEditTotal] = useState("");
  const [editNotes, setEditNotes] = useState("");
  const [savingDetails, setSavingDetails] = useState(false);
  const [confirmDeleteAccount, setConfirmDeleteAccount] = useState(false);
  const [deletingAccount, setDeletingAccount] = useState(false);

  // ---- Selecting & deleting screenshots ----
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());
  const [confirmDeleteOpen, setConfirmDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [toast, setToast] = useState<{ message: string; kind: "success" | "error" } | null>(null);

  // ---- Reading recall effects from a screenshot ----
  const [recall, setRecall] = useState<AccountRecall[]>([]);
  const [readingRecall, setReadingRecall] = useState(false);
  const [recallCandidates, setRecallCandidates] = useState<RecallItem[] | null>(null);
  const [recallChecked, setRecallChecked] = useState<boolean[]>([]);
  const [savingRecall, setSavingRecall] = useState(false);

  // ---- Phase 7: AI sales listing ----
  const [listing, setListing] = useState<Listing | null>(null);
  const [listingText, setListingText] = useState("");
  const [listingSource, setListingSource] = useState<"gemini" | "template" | null>(null);
  const [generatingListing, setGeneratingListing] = useState(false);
  const [savingListing, setSavingListing] = useState(false);
  const [publishingListing, setPublishingListing] = useState(false);
  const [listingCopied, setListingCopied] = useState(false);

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
      const [acc, imgs, acctSkins, acctRecall, acctListing] = await Promise.all([
        getAccount(id),
        getImages(id),
        getAccountSkins(id),
        getAccountRecall(id),
        getListing(id).catch(() => null),
      ]);
      setAccount(acc);
      setImages(imgs);
      setSkins(acctSkins);
      setRecall(acctRecall);
      setListing(acctListing);
      if (acctListing) setListingText(acctListing.content);
    } catch {
      setError("Could not load this account. Is the API running?");
    }
  }, [id]);

  useEffect(() => {
    if (!checkingAuth) load();
  }, [checkingAuth, load]);

  // Fill the editable fields whenever the account (re)loads.
  useEffect(() => {
    if (!account) return;
    setEditTitle(account.title ?? "");
    setEditPrice(account.price != null ? String(account.price) : "");
    setEditStatus(account.status);
    setEditCollector(account.collector_level ?? "");
    setEditRank(account.rank ?? "");
    setEditHighest(account.highest_rank ?? "");
    setEditPoints(account.collection_points != null ? String(account.collection_points) : "");
    setEditSkinsOwned(account.skin_count != null ? String(account.skin_count) : "");
    setEditTotal(account.total_skins != null ? String(account.total_skins) : "");
    setEditNotes(account.notes ?? "");
  }, [account]);

  // Save the editable details.
  async function handleSaveDetails() {
    setSavingDetails(true);
    setError(null);
    try {
      await updateAccount(id, {
        title: editTitle || undefined,
        price: editPrice ? Number(editPrice) : undefined,
        status: editStatus,
        collector_level: editCollector || undefined,
        rank: editRank || undefined,
        highest_rank: editHighest || undefined,
        collection_points: editPoints ? Number(editPoints) : undefined,
        skin_count: editSkinsOwned ? Number(editSkinsOwned) : undefined,
        total_skins: editTotal ? Number(editTotal) : undefined,
        notes: editNotes || undefined,
        is_draft: false, // editing/saving also finalizes a draft
      });
      await load();
      setToast({ message: "Saved", kind: "success" });
    } catch {
      setToast({ message: "Could not save. Please try again.", kind: "error" });
    } finally {
      setSavingDetails(false);
    }
  }

  // Delete the whole account.
  async function handleDeleteAccount() {
    setDeletingAccount(true);
    try {
      await deleteAccount(id);
      router.push("/dashboard");
    } catch {
      setToast({ message: "Could not delete the account.", kind: "error" });
      setDeletingAccount(false);
      setConfirmDeleteAccount(false);
    }
  }

  // ---- Phase 7: AI sales listing ----

  // Ask the AI to write a Burmese sales post from this account's details.
  async function handleGenerateListing() {
    setGeneratingListing(true);
    try {
      const res = await generateListing(id);
      setListingText(res.content);
      setListingSource(res.source);
      setToast({
        message:
          res.source === "gemini"
            ? "Listing written by Gemini AI"
            : "Listing written from the built-in template",
        kind: "success",
      });
    } catch {
      setToast({ message: "Could not generate the listing.", kind: "error" });
    } finally {
      setGeneratingListing(false);
    }
  }

  // Save the (edited) listing text. `approve` marks it approved.
  async function handleSaveListing(approve: boolean) {
    const text = listingText.trim();
    if (!text) {
      setToast({ message: "Write or generate a listing first.", kind: "error" });
      return;
    }
    setSavingListing(true);
    try {
      const saved = await saveListing(id, text, approve ? "approved" : "draft");
      setListing(saved);
      setListingText(saved.content);
      setToast({ message: approve ? "Listing approved" : "Listing saved", kind: "success" });
    } catch {
      setToast({ message: "Could not save the listing.", kind: "error" });
    } finally {
      setSavingListing(false);
    }
  }

  async function handleCopyListing() {
    try {
      await navigator.clipboard.writeText(listingText);
      setListingCopied(true);
      setTimeout(() => setListingCopied(false), 1500);
    } catch {
      setToast({ message: "Could not copy. Select and copy manually.", kind: "error" });
    }
  }

  // Post the approved listing (text + screenshots) to the Telegram channel.
  async function handlePublish() {
    setPublishingListing(true);
    try {
      const res = await publishListing(id);
      // Reflect the new "posted" status in the UI.
      setListing((prev) => (prev ? { ...prev, status: res.status } : prev));
      setToast({
        message:
          res.photos > 0
            ? `Posted to Telegram with ${res.photos} screenshot${res.photos === 1 ? "" : "s"}`
            : "Posted to Telegram",
        kind: "success",
      });
    } catch (err) {
      setToast({
        message: err instanceof Error ? err.message : "Could not publish to Telegram.",
        kind: "error",
      });
    } finally {
      setPublishingListing(false);
    }
  }

  // When the seller picks files, upload them all (one after another).
  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files ?? []);
    if (files.length === 0) return;
    setUploading(true);
    setError(null);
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
    await load(); // refresh the gallery once at the end
    if (failed > 0) {
      setError(`${failed} of ${files.length} uploads failed. Please try those again.`);
    }
    setUploading(false);
    setUploadProgress(null);
    if (fileInputRef.current) fileInputRef.current.value = ""; // reset picker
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
      setDraftRank(result.rank ?? "");
      setDraftHighest(result.highest_rank ?? "");
      setDraftCollector(result.collector_level ?? "");
      setDraftPoints(
        result.collection_points != null ? String(result.collection_points) : "",
      );
      setDraftSkinsOwned(result.skin_count != null ? String(result.skin_count) : "");
      setDraftTotal(result.total_skins != null ? String(result.total_skins) : "");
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
        rank: draftRank || undefined,
        highest_rank: draftHighest || undefined,
        collector_level: draftCollector || undefined,
        collection_points: draftPoints ? Number(draftPoints) : undefined,
        skin_count: draftSkinsOwned ? Number(draftSkinsOwned) : undefined,
        total_skins: draftTotal ? Number(draftTotal) : undefined,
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

  // Read the skins from the newest collection screenshot.
  async function handleReadSkins() {
    setReadingSkins(true);
    setError(null);
    setCandidates(null);
    try {
      const found = await readSkins(id);
      setCandidates(found);
      setChecked(found.map(() => true)); // tick them all by default
    } catch {
      setError(
        "Could not read skins. Upload a collection screenshot first (turn on the in-game 'Owned' filter).",
      );
    } finally {
      setReadingSkins(false);
    }
  }

  // Save the ticked skins to the account.
  async function handleSaveSkins() {
    if (!candidates) return;
    const chosen = candidates.filter((_, i) => checked[i]);
    if (chosen.length === 0) return;
    setSavingSkins(true);
    setError(null);
    try {
      await bulkAddSkins(id, chosen);
      await load();
      setCandidates(null);
    } catch {
      setError("Could not save the skins. Please try again.");
    } finally {
      setSavingSkins(false);
    }
  }

  // Read the recall effects from the newest screenshot.
  async function handleReadRecall() {
    setReadingRecall(true);
    setError(null);
    setRecallCandidates(null);
    try {
      const found = await readRecall(id);
      setRecallCandidates(found);
      setRecallChecked(found.map(() => true)); // tick all by default
    } catch {
      setError(
        "Could not read recall effects. Upload a Recall Effect screenshot first (turn on the in-game 'Owned' filter).",
      );
    } finally {
      setReadingRecall(false);
    }
  }

  // Save the ticked recall effects to the account.
  async function handleSaveRecall() {
    if (!recallCandidates) return;
    const chosen = recallCandidates.filter((_, i) => recallChecked[i]);
    if (chosen.length === 0) return;
    setSavingRecall(true);
    setError(null);
    try {
      await bulkAddRecall(id, chosen);
      await load();
      setRecallCandidates(null);
    } catch {
      setError("Could not save the recall effects. Please try again.");
    } finally {
      setSavingRecall(false);
    }
  }

  // Tick / untick one screenshot.
  function toggleSelect(imageId: number) {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(imageId)) next.delete(imageId);
      else next.add(imageId);
      return next;
    });
  }

  // Delete the ticked screenshots (after the seller confirms).
  async function handleDeleteSelected() {
    const ids = Array.from(selectedIds);
    if (ids.length === 0) return;
    setDeleting(true);
    try {
      for (const imageId of ids) {
        await deleteImage(id, imageId);
      }
      setSelectedIds(new Set());
      await load();
      setToast({ message: `Deleted ${ids.length} screenshot${ids.length > 1 ? "s" : ""}`, kind: "success" });
    } catch {
      setToast({ message: "Could not delete. Please try again.", kind: "error" });
    } finally {
      setDeleting(false);
      setConfirmDeleteOpen(false);
    }
  }

  if (checkingAuth) {
    return <p className="py-20 text-center kmuted">Loading…</p>;
  }

  return (
    <main className="mx-auto max-w-4xl px-4 py-8">
      <Link href="/dashboard" className="text-sm font-medium text-yellow-300 hover:underline">
        ← Back to dashboard
      </Link>

      {error && (
        <p className="mt-4 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-300">
          {error}
        </p>
      )}

      {account && (
        <>
          <header className="mt-4 mb-6">
            <h1 className="kbrand text-2xl font-extrabold">
              {account.title ?? `Account #${account.id}`}
            </h1>
            <p className="mt-1 text-sm kmuted">
              {account.collector_level ? `${account.collector_level} · ` : ""}
              Rank {account.rank ?? "—"}
              {account.highest_rank ? ` (peak ${account.highest_rank})` : ""} ·{" "}
              {account.collection_points ?? 0} CP ·{" "}
              {account.skin_count ?? 0}
              {account.total_skins ? `/${account.total_skins}` : ""} skins ·{" "}
              {account.price
                ? `${Number(account.price).toLocaleString()} ${account.currency}`
                : "no price"}{" "}
              · <span className="font-medium">{account.status}</span>
            </p>
          </header>

          {/* Editable account details */}
          <div className="kcard mb-6 p-5">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-semibold text-white">Account details</h2>
              <button
                onClick={() => setConfirmDeleteAccount(true)}
                className="kbtn-danger !px-3 !py-1.5 text-xs"
              >
                Delete account
              </button>
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <label className="text-sm sm:col-span-2">
                <span className="klabel">Title</span>
                <input
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  placeholder="e.g. Exalted Collector — 348 skins"
                  className="kinput"
                />
              </label>
              <label className="text-sm">
                <span className="klabel">Price (MMK)</span>
                <input
                  type="number"
                  value={editPrice}
                  onChange={(e) => setEditPrice(e.target.value)}
                  className="kinput"
                />
              </label>
              <label className="text-sm">
                <span className="klabel">Status</span>
                <select
                  value={editStatus}
                  onChange={(e) => setEditStatus(e.target.value as Account["status"])}
                  className="kinput"
                >
                  <option value="Available">Available</option>
                  <option value="Reserved">Reserved</option>
                  <option value="Sold">Sold</option>
                </select>
              </label>
              <label className="text-sm">
                <span className="klabel">Collector level</span>
                <input
                  value={editCollector}
                  onChange={(e) => setEditCollector(e.target.value)}
                  placeholder="e.g. Exalted Collector III"
                  className="kinput"
                />
              </label>
              <label className="text-sm">
                <span className="klabel">Current rank</span>
                <input
                  value={editRank}
                  onChange={(e) => setEditRank(e.target.value)}
                  placeholder="e.g. Mythic 98"
                  className="kinput"
                />
              </label>
              <label className="text-sm">
                <span className="klabel">Highest rank</span>
                <input
                  value={editHighest}
                  onChange={(e) => setEditHighest(e.target.value)}
                  placeholder="e.g. Mythic 100"
                  className="kinput"
                />
              </label>
              <label className="text-sm">
                <span className="klabel">Collection points</span>
                <input
                  type="number"
                  value={editPoints}
                  onChange={(e) => setEditPoints(e.target.value)}
                  className="kinput"
                />
              </label>
              <label className="text-sm">
                <span className="klabel">Skins owned</span>
                <input
                  type="number"
                  value={editSkinsOwned}
                  onChange={(e) => setEditSkinsOwned(e.target.value)}
                  className="kinput"
                />
              </label>
              <label className="text-sm">
                <span className="klabel">Total skins</span>
                <input
                  type="number"
                  value={editTotal}
                  onChange={(e) => setEditTotal(e.target.value)}
                  className="kinput"
                />
              </label>
              <label className="text-sm sm:col-span-2 lg:col-span-3">
                <span className="klabel">Notes</span>
                <textarea
                  rows={2}
                  value={editNotes}
                  onChange={(e) => setEditNotes(e.target.value)}
                  className="kinput"
                />
              </label>
            </div>
            <button
              onClick={handleSaveDetails}
              disabled={savingDetails}
              className="kbtn-primary mt-4"
            >
              {savingDetails ? "Saving…" : "Save details"}
            </button>
          </div>

          {/* Upload */}
          <div className="kcard mb-6 p-5">
            <h2 className="mb-1 text-lg font-semibold text-white">
              Upload screenshots
            </h2>
            <p className="mb-3 text-sm kmuted">
              You can select <strong className="text-zinc-200">several at once</strong> (hold Ctrl or Shift to
              pick many).
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              multiple
              onChange={handleFileChange}
              disabled={uploading}
              className="block text-sm text-zinc-300 file:mr-3 file:rounded-lg file:border-0 file:bg-yellow-400 file:px-4 file:py-2 file:text-sm file:font-bold file:text-black hover:file:bg-yellow-300"
            />
            {uploading && (
              <p className="mt-2 text-sm kmuted">
                {uploadProgress
                  ? `Uploading ${uploadProgress.done} of ${uploadProgress.total}…`
                  : "Uploading…"}
              </p>
            )}
          </div>

          {/* Read details with AI (OCR) */}
          <div className="kcard mb-6 p-5">
            <h2 className="mb-1 text-lg font-semibold text-white">
              🤖 Read details from screenshot (AI)
            </h2>
            <p className="mb-3 text-sm kmuted">
              Upload your <strong className="text-zinc-200">profile</strong> and <strong className="text-zinc-200">collection</strong>{" "}
              screenshots above, then click. The AI reads across <strong className="text-zinc-200">all</strong>{" "}
              of them and fills in the collector level, collection points, skins
              owned, and current rank. Fix anything before saving.
            </p>
            <button
              onClick={handleScan}
              disabled={scanning || images.length === 0}
              className="kbtn-primary"
            >
              {scanning ? "Reading…" : "Read all screenshots"}
            </button>
            {images.length === 0 && (
              <p className="mt-2 text-sm kfaint">
                Upload a screenshot first.
              </p>
            )}
            {applied && (
              <p className="mt-2 text-sm font-medium text-yellow-300">
                ✓ Saved to the account.
              </p>
            )}

            {/* Editable suggestion box */}
            {suggestion && (
              <div className="mt-4 rounded-xl border border-white/10 bg-white/[0.03] p-4">
                <p className="mb-3 text-sm kmuted">
                  Here is what the AI read. Correct anything, then click{" "}
                  <strong className="text-zinc-200">Save to account</strong>.
                </p>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  <label className="text-sm">
                    <span className="klabel">
                      Collector level
                    </span>
                    <input
                      value={draftCollector}
                      onChange={(e) => setDraftCollector(e.target.value)}
                      placeholder="e.g. Exalted Collector III"
                      className="kinput"
                    />
                  </label>
                  <label className="text-sm">
                    <span className="klabel">
                      Current rank
                    </span>
                    <input
                      value={draftRank}
                      onChange={(e) => setDraftRank(e.target.value)}
                      placeholder="e.g. Mythic 98"
                      className="kinput"
                    />
                  </label>
                  <label className="text-sm">
                    <span className="klabel">
                      Highest rank
                    </span>
                    <input
                      value={draftHighest}
                      onChange={(e) => setDraftHighest(e.target.value)}
                      placeholder="e.g. Mythic 100"
                      className="kinput"
                    />
                  </label>
                  <label className="text-sm">
                    <span className="klabel">
                      Collection points
                    </span>
                    <input
                      type="number"
                      value={draftPoints}
                      onChange={(e) => setDraftPoints(e.target.value)}
                      placeholder="not found"
                      className="kinput"
                    />
                  </label>
                  <label className="text-sm">
                    <span className="klabel">
                      Skins owned
                    </span>
                    <input
                      type="number"
                      value={draftSkinsOwned}
                      onChange={(e) => setDraftSkinsOwned(e.target.value)}
                      placeholder="not found"
                      className="kinput"
                    />
                  </label>
                  <label className="text-sm">
                    <span className="klabel">
                      Total skins
                    </span>
                    <input
                      type="number"
                      value={draftTotal}
                      onChange={(e) => setDraftTotal(e.target.value)}
                      placeholder="e.g. 1165"
                      className="kinput"
                    />
                  </label>
                </div>

                <div className="mt-4 flex items-center gap-3">
                  <button
                    onClick={handleApply}
                    disabled={applying}
                    className="kbtn-primary"
                  >
                    {applying ? "Saving…" : "Save to account"}
                  </button>
                  <button
                    onClick={() => setSuggestion(null)}
                    className="kbtn-ghost"
                  >
                    Cancel
                  </button>
                </div>

                {/* Raw text the AI read (for checking) */}
                <button
                  onClick={() => setShowRaw((v) => !v)}
                  className="mt-3 text-xs kfaint underline hover:text-yellow-300"
                >
                  {showRaw ? "Hide" : "Show"} all text the AI read
                </button>
                {showRaw && (
                  <pre className="mt-2 max-h-40 overflow-auto rounded-lg border border-white/10 bg-black/30 p-3 text-xs whitespace-pre-wrap text-zinc-300">
                    {suggestion.raw_text || "(no text found)"}
                  </pre>
                )}
              </div>
            )}
          </div>

          {/* Read skins from a collection screenshot (AI OCR) */}
          <div className="kcard mb-6 p-5">
            <h2 className="mb-1 text-lg font-semibold text-white">
              🎮 Read skins from screenshot (AI)
            </h2>
            <p className="mb-3 text-sm kmuted">
              Turn on the in-game <strong className="text-zinc-200">&quot;Owned&quot;</strong> filter, screenshot a
              Collection page and upload it above, then click below. The AI reads
              the skin names; tick the ones to keep and save.
            </p>
            <button
              onClick={handleReadSkins}
              disabled={readingSkins || images.length === 0}
              className="kbtn-primary"
            >
              {readingSkins ? "Reading…" : "Read skins from all screenshots"}
            </button>
            {images.length === 0 && (
              <p className="mt-2 text-sm kfaint">Upload a screenshot first.</p>
            )}

            {candidates && candidates.length === 0 && (
              <p className="mt-3 text-sm kmuted">
                No skins found. Make sure the screenshot is a Collection page
                showing skin names and heroes.
              </p>
            )}

            {candidates && candidates.length > 0 && (
              <div className="mt-4 rounded-xl border border-white/10 bg-white/[0.03] p-4">
                <p className="mb-3 text-sm kmuted">
                  Found <strong className="text-zinc-200">{candidates.length}</strong> skins. Untick any
                  that are wrong, then save.
                </p>
                <ul className="max-h-72 space-y-1 overflow-auto">
                  {candidates.map((c, i) => (
                    <li key={`${c.skin_name}-${i}`}>
                      <label className="flex items-center gap-2 rounded-lg px-2 py-1 text-sm hover:bg-white/5">
                        <input
                          type="checkbox"
                          checked={checked[i] ?? false}
                          onChange={(e) => {
                            const next = [...checked];
                            next[i] = e.target.checked;
                            setChecked(next);
                          }}
                          className="accent-yellow-400"
                        />
                        <span className="font-medium text-zinc-100">
                          {c.skin_name}
                        </span>
                        <span className="kfaint">
                          {c.hero_name ?? ""} {c.rarity ? `· ${c.rarity}` : ""}
                        </span>
                      </label>
                    </li>
                  ))}
                </ul>
                <div className="mt-4 flex items-center gap-3">
                  <button
                    onClick={handleSaveSkins}
                    disabled={savingSkins || checked.every((c) => !c)}
                    className="kbtn-primary"
                  >
                    {savingSkins
                      ? "Saving…"
                      : `Save ${checked.filter(Boolean).length} skins`}
                  </button>
                  <button
                    onClick={() => setCandidates(null)}
                    className="kbtn-ghost"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Skins this account owns */}
          <div className="mb-6">
            <h2 className="mb-3 text-lg font-semibold text-white">
              Skins ({skins.length})
            </h2>
            {skins.length === 0 ? (
              <p className="kmuted">
                No skins recorded yet. Use &quot;Read skins&quot; above.
              </p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {skins.map((s) => (
                  <span
                    key={s.id}
                    className="inline-flex items-center gap-1 rounded-full border border-white/12 bg-white/5 px-3 py-1 text-sm text-zinc-100"
                  >
                    {s.skin_name}
                    {s.rarity ? (
                      <span className="text-xs text-yellow-300/80">· {s.rarity}</span>
                    ) : null}
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Read recall effects from a screenshot (AI OCR) */}
          <div className="kcard mb-6 p-5">
            <h2 className="mb-1 text-lg font-semibold text-white">
              ✨ Read recall effects from screenshot (AI)
            </h2>
            <p className="mb-3 text-sm kmuted">
              Turn on the in-game <strong className="text-zinc-200">&quot;Owned&quot;</strong> filter, screenshot the
              Recall Effect page and upload it above, then click below. Each effect
              is shown <strong className="text-zinc-200">with its picture</strong> so you (and buyers) recognise it.
            </p>
            <button
              onClick={handleReadRecall}
              disabled={readingRecall || images.length === 0}
              className="kbtn-primary"
            >
              {readingRecall ? "Reading…" : "Read recall effects"}
            </button>
            {images.length === 0 && (
              <p className="mt-2 text-sm kfaint">Upload a screenshot first.</p>
            )}

            {recallCandidates && recallCandidates.length === 0 && (
              <p className="mt-3 text-sm kmuted">
                No recall effects found. Make sure the screenshot is the Recall
                Effect page.
              </p>
            )}

            {recallCandidates && recallCandidates.length > 0 && (
              <div className="mt-4 rounded-xl border border-white/10 bg-white/[0.03] p-4">
                <p className="mb-3 text-sm kmuted">
                  Found <strong className="text-zinc-200">{recallCandidates.length}</strong>. Untick any that
                  aren&apos;t owned, then save.
                </p>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
                  {recallCandidates.map((c, i) => (
                    <label
                      key={`${c.effect_name}-${i}`}
                      className={`flex cursor-pointer flex-col items-center rounded-xl border p-2 text-center transition ${
                        recallChecked[i]
                          ? "border-yellow-400/60 bg-yellow-400/10"
                          : "border-white/10 bg-white/[0.03]"
                      }`}
                    >
                      {c.image_url ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img
                          src={fileUrl(c.image_url)}
                          alt={c.effect_name}
                          className="mb-1 h-20 w-20 rounded-lg object-cover"
                        />
                      ) : (
                        <div className="mb-1 flex h-20 w-20 items-center justify-center rounded-lg bg-white/5 text-xs text-zinc-500">
                          no image
                        </div>
                      )}
                      <span className="text-xs font-medium text-zinc-100">
                        {c.effect_name}
                      </span>
                      <span className="mt-1 flex items-center gap-1 text-xs kfaint">
                        <input
                          type="checkbox"
                          checked={recallChecked[i] ?? false}
                          onChange={(e) => {
                            const next = [...recallChecked];
                            next[i] = e.target.checked;
                            setRecallChecked(next);
                          }}
                          className="accent-yellow-400"
                        />
                        owned
                      </span>
                    </label>
                  ))}
                </div>
                <div className="mt-4 flex items-center gap-3">
                  <button
                    onClick={handleSaveRecall}
                    disabled={savingRecall || recallChecked.every((c) => !c)}
                    className="kbtn-primary"
                  >
                    {savingRecall
                      ? "Saving…"
                      : `Save ${recallChecked.filter(Boolean).length} effects`}
                  </button>
                  <button
                    onClick={() => setRecallCandidates(null)}
                    className="kbtn-ghost"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Recall effects this account owns */}
          <div className="mb-6">
            <h2 className="mb-3 text-lg font-semibold text-white">
              Recall effects ({recall.length})
            </h2>
            {recall.length === 0 ? (
              <p className="kmuted">
                No recall effects recorded yet. Use &quot;Read recall effects&quot; above.
              </p>
            ) : (
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
                {recall.map((r) => (
                  <div
                    key={r.id}
                    className="flex flex-col items-center rounded-xl border border-white/10 bg-white/[0.03] p-2 text-center"
                  >
                    {r.image_url ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img
                        src={fileUrl(r.image_url)}
                        alt={r.effect_name}
                        className="mb-1 h-20 w-20 rounded-lg object-cover"
                      />
                    ) : null}
                    <span className="text-xs font-medium text-zinc-100">
                      {r.effect_name}
                    </span>
                    {r.tier ? (
                      <span className="text-xs text-yellow-300">{r.tier}</span>
                    ) : null}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Phase 7 — AI sales listing */}
          <div className="kcard mb-6 p-5">
            <div className="mb-1 flex flex-wrap items-center gap-2">
              <h2 className="text-lg font-semibold text-white">
                📣 Sales listing (Burmese) — AI
              </h2>
              {listingSource && (
                <span
                  className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold ${
                    listingSource === "gemini"
                      ? "border-yellow-400/40 bg-yellow-400/15 text-yellow-200"
                      : "border-white/15 bg-white/10 text-zinc-300"
                  }`}
                >
                  {listingSource === "gemini" ? "Gemini AI" : "Template"}
                </span>
              )}
              {listing && (
                <span
                  className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold ${
                    listing.status === "approved"
                      ? "border-yellow-400/40 bg-yellow-400/15 text-yellow-200"
                      : listing.status === "posted"
                        ? "border-emerald-400/40 bg-emerald-400/15 text-emerald-200"
                        : "border-orange-400/40 bg-orange-400/15 text-orange-200"
                  }`}
                >
                  {listing.status}
                </span>
              )}
            </div>
            <p className="mb-3 text-sm kmuted">
              Turn this account&apos;s details, skins, and recall effects into a
              ready-to-post Burmese sales message. Generate it, edit anything, then
              save or approve.
            </p>

            <button
              onClick={handleGenerateListing}
              disabled={generatingListing}
              className="kbtn-primary"
            >
              {generatingListing ? "Generating…" : "✨ Generate listing (AI)"}
            </button>

            <textarea
              value={listingText}
              onChange={(e) => setListingText(e.target.value)}
              rows={12}
              placeholder="Click “Generate listing” to let the AI write a Burmese post — or type your own here."
              className="kinput mt-4 font-mono leading-relaxed"
            />

            <div className="mt-3 flex flex-wrap items-center gap-3">
              <button
                onClick={() => handleSaveListing(false)}
                disabled={savingListing || !listingText.trim()}
                className="kbtn-ghost"
              >
                {savingListing ? "Saving…" : "Save draft"}
              </button>
              <button
                onClick={() => handleSaveListing(true)}
                disabled={savingListing || !listingText.trim()}
                className="inline-flex items-center justify-center gap-2 rounded-xl border border-emerald-400/50 bg-emerald-400/15 px-4 py-2 text-sm font-semibold text-emerald-200 transition hover:bg-emerald-400/25 disabled:opacity-50"
              >
                ✓ Approve
              </button>
              <button
                onClick={handleCopyListing}
                disabled={!listingText.trim()}
                className="kbtn-ghost"
              >
                {listingCopied ? "Copied ✓" : "Copy"}
              </button>
              <button
                onClick={handlePublish}
                disabled={
                  publishingListing ||
                  !(listing?.status === "approved" || listing?.status === "posted")
                }
                title={
                  listing?.status === "approved" || listing?.status === "posted"
                    ? "Post this listing + screenshots to your Telegram channel"
                    : "Approve the listing first, then you can publish it."
                }
                className="kbtn-primary"
              >
                {publishingListing
                  ? "Publishing…"
                  : listing?.status === "posted"
                    ? "✈ Re-post to Telegram"
                    : "✈ Publish to Telegram"}
              </button>
              {listing?.status === "posted" && (
                <span className="text-xs font-medium text-emerald-300">
                  Posted to Telegram ✓
                </span>
              )}
              {listing?.status !== "approved" && listing?.status !== "posted" && (
                <span className="text-xs kfaint">
                  Approve the listing to enable Telegram publishing.
                </span>
              )}
            </div>
          </div>

          {/* Gallery */}
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-lg font-semibold text-white">
              Screenshots ({images.length})
            </h2>
            {images.length > 0 && (
              <div className="flex items-center gap-2 text-sm">
                {selectedIds.size > 0 ? (
                  <>
                    <span className="kmuted">{selectedIds.size} selected</span>
                    <button
                      onClick={() => setSelectedIds(new Set())}
                      className="kbtn-ghost !px-3 !py-1.5"
                    >
                      Clear
                    </button>
                    <button
                      onClick={() => setConfirmDeleteOpen(true)}
                      className="kbtn-danger !px-3 !py-1.5"
                    >
                      Delete {selectedIds.size}
                    </button>
                  </>
                ) : (
                  <button
                    onClick={() => setSelectedIds(new Set(images.map((i) => i.id)))}
                    className="kbtn-ghost !px-3 !py-1.5"
                  >
                    Select all
                  </button>
                )}
              </div>
            )}
          </div>
          {images.length === 0 ? (
            <p className="kmuted">No screenshots uploaded yet.</p>
          ) : (
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4">
              {images.map((img) => {
                const selected = selectedIds.has(img.id);
                return (
                  <div
                    key={img.id}
                    className={`relative overflow-hidden rounded-xl border bg-white/5 ${
                      selected
                        ? "border-yellow-400 ring-2 ring-yellow-400/40"
                        : "border-white/10"
                    }`}
                  >
                    <label
                      className="absolute left-2 top-2 z-10 flex h-6 w-6 cursor-pointer items-center justify-center rounded-md bg-zinc-900/80 ring-1 ring-white/20 shadow"
                      title="Select this screenshot"
                    >
                      <input
                        type="checkbox"
                        checked={selected}
                        onChange={() => toggleSelect(img.id)}
                        className="h-4 w-4 cursor-pointer accent-yellow-400"
                      />
                    </label>
                    <a href={fileUrl(img.file_path)} target="_blank" rel="noreferrer">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img
                        src={fileUrl(img.file_path)}
                        alt="account screenshot"
                        className="h-32 w-full object-cover"
                      />
                    </a>
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}

      <ConfirmDialog
        open={confirmDeleteOpen}
        title="Delete screenshots?"
        message={`This will permanently remove ${selectedIds.size} selected screenshot${selectedIds.size > 1 ? "s" : ""}. This can't be undone.`}
        confirmLabel="Delete"
        danger
        busy={deleting}
        onConfirm={handleDeleteSelected}
        onCancel={() => setConfirmDeleteOpen(false)}
      />
      <ConfirmDialog
        open={confirmDeleteAccount}
        title="Delete this account?"
        message="This permanently removes the account and all its skins, recall effects, and screenshots. This can't be undone."
        confirmLabel="Delete account"
        danger
        busy={deletingAccount}
        onConfirm={handleDeleteAccount}
        onCancel={() => setConfirmDeleteAccount(false)}
      />
      <Toast
        message={toast?.message ?? null}
        kind={toast?.kind}
        onDone={() => setToast(null)}
      />
    </main>
  );
}

// Default export: wrap the page in <Suspense> so Next.js 16 can prerender it
// cleanly even though the inner component reads the URL at runtime.
export default function AccountDetailPage() {
  return (
    <Suspense
      fallback={<p className="py-20 text-center kmuted">Loading…</p>}
    >
      <AccountDetailInner />
    </Suspense>
  );
}
