"use client";

/**
 * dashboard/accounts/[id]/page.tsx
 * --------------------------------
 * Account detail page. Shows one account's info, lets the seller
 * upload screenshots, and shows all uploaded screenshots.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  Account,
  AccountImage,
  getAccount,
  getImages,
  uploadImage,
  fileUrl,
} from "@/lib/api";
import { getToken } from "@/lib/auth";

export default function AccountDetailPage() {
  const params = useParams();
  const router = useRouter();
  const id = Number(params.id);

  const [checkingAuth, setCheckingAuth] = useState(true);
  const [account, setAccount] = useState<Account | null>(null);
  const [images, setImages] = useState<AccountImage[]>([]);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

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
      const [acc, imgs] = await Promise.all([getAccount(id), getImages(id)]);
      setAccount(acc);
      setImages(imgs);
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

  if (checkingAuth) {
    return <p className="py-20 text-center text-gray-500">Loading…</p>;
  }

  return (
    <main className="mx-auto max-w-4xl px-4 py-8">
      <Link
        href="/dashboard"
        className="text-sm text-blue-600 hover:underline"
      >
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
              {account.skin_count ?? 0} skins ·{" "}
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
