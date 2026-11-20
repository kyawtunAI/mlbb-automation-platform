/**
 * auth.ts
 * -------
 * Small helpers to remember who is logged in.
 * We save the login token in the browser (localStorage) so the user
 * stays logged in until they log out.
 */

const TOKEN_KEY = "mlbb_token";
const USER_KEY = "mlbb_user";

export type AuthUser = {
  id: number;
  username: string;
  email: string | null;
  role: string;
};

// Save the token + user after a successful login.
export function saveAuth(token: string, user: AuthUser) {
  try {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  } catch {
    // localStorage may be blocked in some browsers; ignore safely.
  }
}

// Get the saved token (or null if not logged in).
export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

// Get the saved user (or null).
export function getUser(): AuthUser | null {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

// Forget the login (log out).
export function clearAuth() {
  try {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  } catch {
    // ignore
  }
}

// Build the header that proves we are logged in, for API calls.
export function authHeaders(): Record<string, string> {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}
