/**
 * api.ts
 * -------
 * All the functions the website uses to talk to our backend API (Phase 2).
 * One place for all API calls keeps the code tidy.
 */

import { authHeaders, AuthUser } from "./auth";

// The address of the backend. Comes from .env.local (NEXT_PUBLIC_API_URL).
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

// The shape of one account coming back from the API.
export type Account = {
  id: number;
  seller_id: number | null;
  title: string | null;
  level: number | null;
  rank: string | null;
  highest_rank: string | null;
  collector_level: string | null;
  collection_points: number | null;
  skin_count: number | null;
  total_skins: number | null;
  price: string | null; // the API sends price as text, e.g. "250000.00"
  currency: string;
  status: "Available" | "Reserved" | "Sold";
  is_draft: boolean;
  notes: string | null;
  created_at: string;
  updated_at: string;
};

// The shape of the data we SEND to create a new account.
export type NewAccount = {
  title?: string;
  level?: number;
  rank?: string;
  highest_rank?: string;
  collector_level?: string;
  collection_points?: number;
  skin_count?: number;
  total_skins?: number;
  price?: number;
  currency?: string;
  status?: "Available" | "Reserved" | "Sold";
  is_draft?: boolean;
  notes?: string;
};

// One uploaded screenshot.
export type AccountImage = {
  id: number;
  account_id: number;
  file_path: string; // e.g. /uploads/abc.png
  image_type: string | null;
  created_at: string;
};

// What the OCR (screenshot reader) sends back.
export type OcrResult = {
  level: number | null;
  rank: string | null;
  highest_rank: string | null;
  collector_level: string | null;
  collection_points: number | null;
  skin_count: number | null;
  total_skins: number | null;
  raw_text: string;
  lines: string[];
};

// Build a full URL for an uploaded file (so the browser can show it).
export function fileUrl(path: string): string {
  return `${API_URL}${path}`;
}

// Get all accounts. (Needs login — the API returns only YOUR accounts.)
export async function getAccounts(): Promise<Account[]> {
  const res = await fetch(`${API_URL}/accounts`, {
    cache: "no-store",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Failed to load accounts");
  return res.json();
}

// Get one account by id. (Needs login — only if it's YOUR account.)
export async function getAccount(id: number): Promise<Account> {
  const res = await fetch(`${API_URL}/accounts/${id}`, {
    cache: "no-store",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Failed to load account");
  return res.json();
}

// Get all screenshots for one account. (Needs login.)
export async function getImages(accountId: number): Promise<AccountImage[]> {
  const res = await fetch(`${API_URL}/accounts/${accountId}/images`, {
    cache: "no-store",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Failed to load images");
  return res.json();
}

// Upload one screenshot for an account. (Needs login.)
export async function uploadImage(
  accountId: number,
  file: File,
): Promise<AccountImage> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_URL}/accounts/${accountId}/images`, {
    method: "POST",
    headers: { ...authHeaders() }, // no Content-Type: the browser sets it for files
    body: formData,
  });
  if (!res.ok) throw new Error("Upload failed");
  return res.json();
}

// Delete one screenshot. (Needs login.)
export async function deleteImage(
  accountId: number,
  imageId: number,
): Promise<void> {
  const res = await fetch(`${API_URL}/accounts/${accountId}/images/${imageId}`, {
    method: "DELETE",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Failed to delete screenshot");
}

// Create a new account. (Needs login — we add the token header.)
export async function createAccount(data: NewAccount): Promise<Account> {
  const res = await fetch(`${API_URL}/accounts`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to create account");
  return res.json();
}

// Delete an account and all its data (skins, recall, screenshots). (Needs login.)
export async function deleteAccount(id: number): Promise<void> {
  const res = await fetch(`${API_URL}/accounts/${id}`, {
    method: "DELETE",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Failed to delete account");
}

// Change an account's status (Available / Reserved / Sold). (Needs login.)
export async function updateStatus(
  id: number,
  status: Account["status"],
): Promise<Account> {
  const res = await fetch(`${API_URL}/accounts/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({ status }),
  });
  if (!res.ok) throw new Error("Failed to update status");
  return res.json();
}

// Update any fields of an account (used to apply OCR suggestions). (Needs login.)
export async function updateAccount(
  id: number,
  fields: Partial<NewAccount>,
): Promise<Account> {
  const res = await fetch(`${API_URL}/accounts/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(fields),
  });
  if (!res.ok) throw new Error("Failed to update account");
  return res.json();
}

// Read text from an account's screenshot (AI OCR). (Needs login.)
export async function scanScreenshot(
  accountId: number,
  imageId?: number,
): Promise<OcrResult> {
  const url =
    imageId != null
      ? `${API_URL}/accounts/${accountId}/ocr?image_id=${imageId}`
      : `${API_URL}/accounts/${accountId}/ocr`;
  const res = await fetch(url, {
    method: "POST",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Could not read the screenshot");
  return res.json();
}

// ---------- Phase 6: Account skins (filled by the OCR skin reader) ----------

// One skin an account owns.
export type AccountSkin = {
  id: number;
  account_id: number;
  skin_name: string;
  hero_name: string | null;
  rarity: string | null;
  verified: boolean;
  created_at: string;
};

// List the skins recorded for an account. (Needs login.)
export async function getAccountSkins(accountId: number): Promise<AccountSkin[]> {
  const res = await fetch(`${API_URL}/accounts/${accountId}/skins`, {
    cache: "no-store",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Failed to load skins");
  return res.json();
}

// Save a skin onto an account (the seller confirmed it). (Needs login.)
export async function confirmSkin(
  accountId: number,
  data: { skin_name: string; hero_name?: string | null; rarity?: string | null },
): Promise<AccountSkin> {
  const res = await fetch(`${API_URL}/accounts/${accountId}/skins`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to save skin");
  return res.json();
}

// One skin read from a collection screenshot (before saving).
export type SkinRead = {
  skin_name: string;
  hero_name: string | null;
  rarity: string | null;
};

// Read the owned skins from an account's newest collection screenshot. (Needs login.)
export async function readSkins(
  accountId: number,
  imageId?: number,
): Promise<SkinRead[]> {
  const url =
    imageId != null
      ? `${API_URL}/accounts/${accountId}/read-skins?image_id=${imageId}`
      : `${API_URL}/accounts/${accountId}/read-skins`;
  const res = await fetch(url, { method: "POST", headers: { ...authHeaders() } });
  if (!res.ok) throw new Error("Could not read skins from the screenshot");
  return res.json();
}

// Save many confirmed skins at once. (Needs login.)
export async function bulkAddSkins(
  accountId: number,
  skins: SkinRead[],
): Promise<AccountSkin[]> {
  const res = await fetch(`${API_URL}/accounts/${accountId}/skins/bulk`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({ skins }),
  });
  if (!res.ok) throw new Error("Failed to save skins");
  return res.json();
}

// ---------- Phase 6: Recall effects ----------

// One recall effect (read from a screenshot, or saved on an account).
export type RecallItem = {
  effect_name: string;
  tier: string | null;
  image_url: string | null; // e.g. /recall-images/fire_crown.png
};

export type AccountRecall = RecallItem & {
  id: number;
  account_id: number;
  created_at: string;
};

// Read the recall effects shown on an account's newest screenshot. (Needs login.)
export async function readRecall(
  accountId: number,
  imageId?: number,
): Promise<RecallItem[]> {
  const url =
    imageId != null
      ? `${API_URL}/accounts/${accountId}/read-recall?image_id=${imageId}`
      : `${API_URL}/accounts/${accountId}/read-recall`;
  const res = await fetch(url, { method: "POST", headers: { ...authHeaders() } });
  if (!res.ok) throw new Error("Could not read recall effects");
  return res.json();
}

// List the recall effects recorded for an account. (Needs login.)
export async function getAccountRecall(accountId: number): Promise<AccountRecall[]> {
  const res = await fetch(`${API_URL}/accounts/${accountId}/recall`, {
    cache: "no-store",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Failed to load recall effects");
  return res.json();
}

// Save many recall effects at once. (Needs login.)
export async function bulkAddRecall(
  accountId: number,
  effects: RecallItem[],
): Promise<AccountRecall[]> {
  const res = await fetch(`${API_URL}/accounts/${accountId}/recall/bulk`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({ effects }),
  });
  if (!res.ok) throw new Error("Failed to save recall effects");
  return res.json();
}

// ---------- Phase 7: AI sales listing ----------

// A sales listing saved for an account.
export type Listing = {
  id: number;
  account_id: number;
  language: string;
  content: string;
  status: "draft" | "approved" | "posted";
  created_at: string;
  updated_at: string;
};

// What the "generate" endpoint returns: fresh text + which engine wrote it.
export type GeneratedListing = {
  content: string;
  source: "gemini" | "template";
};

// Ask the AI to write a Burmese sales post for an account (not saved yet). (Needs login.)
export async function generateListing(accountId: number): Promise<GeneratedListing> {
  const res = await fetch(`${API_URL}/accounts/${accountId}/listing/generate`, {
    method: "POST",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Could not generate the listing");
  return res.json();
}

// Get the saved listing for an account (or null if none yet). (Needs login.)
export async function getListing(accountId: number): Promise<Listing | null> {
  const res = await fetch(`${API_URL}/accounts/${accountId}/listing`, {
    cache: "no-store",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Failed to load the listing");
  return res.json();
}

// Save (or update) the seller-approved listing text. (Needs login.)
export async function saveListing(
  accountId: number,
  content: string,
  status?: Listing["status"],
): Promise<Listing> {
  const res = await fetch(`${API_URL}/accounts/${accountId}/listing`, {
    method: "PUT",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({ content, status }),
  });
  if (!res.ok) throw new Error("Failed to save the listing");
  return res.json();
}

// Publish the approved listing to Telegram (text + account screenshots). (Needs login.)
export async function publishListing(
  accountId: number,
): Promise<{ ok: boolean; photos: number; status: Listing["status"] }> {
  const res = await fetch(`${API_URL}/accounts/${accountId}/listing/publish`, {
    method: "POST",
    headers: { ...authHeaders() },
  });
  if (!res.ok) {
    // Surface the backend's helpful message (e.g. "Telegram is not set up...").
    let detail = "Could not publish to Telegram";
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return res.json();
}

// ---------- Phase 11.2: per-seller Telegram settings ----------

// The seller's Telegram setup. The raw bot token is never sent back — we only
// learn whether one is set and its last 4 characters.
export type TelegramSettings = {
  channel_id: string | null;
  seller_chat_id: string | null;
  contact_username: string | null; // seller's own @handle shown to buyers
  bot_token_set: boolean;
  bot_token_hint: string | null; // e.g. "…sLhk"
};

// What we SEND to save settings. Omit a field to leave it unchanged; "" clears it.
export type TelegramSettingsUpdate = {
  bot_token?: string;
  channel_id?: string;
  seller_chat_id?: string;
  contact_username?: string;
};

// Result of the "Test connection" button.
export type TelegramTestResult = {
  ok: boolean;
  bot: string | null;
  channel: string | null;
  detail: string | null;
};

// Read the seller's Telegram setup. (Needs login.)
export async function getTelegramSettings(): Promise<TelegramSettings> {
  const res = await fetch(`${API_URL}/settings/telegram`, {
    cache: "no-store",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Failed to load Telegram settings");
  return res.json();
}

// Save the seller's Telegram setup. (Needs login.)
export async function saveTelegramSettings(
  update: TelegramSettingsUpdate,
): Promise<TelegramSettings> {
  const res = await fetch(`${API_URL}/settings/telegram`, {
    method: "PUT",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(update),
  });
  if (!res.ok) throw new Error("Failed to save Telegram settings");
  return res.json();
}

// Check the saved bot token + channel against Telegram. (Needs login.)
export async function testTelegramConnection(): Promise<TelegramTestResult> {
  const res = await fetch(`${API_URL}/settings/telegram/test`, {
    method: "POST",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Could not test the connection");
  return res.json();
}

// ---------- Login / Sign up ----------

// Log in. Returns the token and user.
export async function login(
  username: string,
  password: string,
): Promise<{ access_token: string; token_type: string; user: AuthUser }> {
  const res = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) throw new Error("Wrong username or password");
  return res.json();
}

// Sign up (create a new seller account).
export async function register(
  username: string,
  email: string,
  password: string,
): Promise<AuthUser> {
  const res = await fetch(`${API_URL}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, email: email || undefined, password }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new Error(data?.detail ?? "Could not create account");
  }
  return res.json();
}
