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
  collection_points: number | null;
  skin_count: number | null;
  price: string | null; // the API sends price as text, e.g. "250000.00"
  currency: string;
  status: "Available" | "Reserved" | "Sold";
  notes: string | null;
  created_at: string;
  updated_at: string;
};

// The shape of the data we SEND to create a new account.
export type NewAccount = {
  title?: string;
  level?: number;
  rank?: string;
  collection_points?: number;
  skin_count?: number;
  price?: number;
  currency?: string;
  status?: "Available" | "Reserved" | "Sold";
  notes?: string;
};

// Get all accounts.
export async function getAccounts(): Promise<Account[]> {
  const res = await fetch(`${API_URL}/accounts`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to load accounts");
  return res.json();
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
