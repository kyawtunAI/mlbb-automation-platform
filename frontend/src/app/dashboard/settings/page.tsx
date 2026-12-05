"use client";

/**
 * dashboard/settings/page.tsx
 * ---------------------------
 * Phase 11.2 — "Bring your own bot".
 * Each seller connects their OWN Telegram bot + channel here. The token is a
 * secret: it is sent to our backend and stored there, but the backend never
 * sends it back (we only show the last 4 characters). Publishing and the
 * chatbot then run under this seller's own bot.
 */

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import {
  TelegramSettings,
  getTelegramSettings,
  saveTelegramSettings,
  testTelegramConnection,
} from "@/lib/api";
import { getToken } from "@/lib/auth";
import Toast from "@/components/Toast";

export default function SettingsPage() {
  const router = useRouter();
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [loading, setLoading] = useState(true);
  const [settings, setSettings] = useState<TelegramSettings | null>(null);

  const [botToken, setBotToken] = useState("");   // only sent if the user types one
  const [channelId, setChannelId] = useState("");
  const [sellerChatId, setSellerChatId] = useState("");

  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testMsg, setTestMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [toast, setToast] = useState<{ message: string; kind: "success" | "error" } | null>(null);

  useEffect(() => {
    if (!getToken()) router.replace("/login");
    else setCheckingAuth(false);
  }, [router]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const s = await getTelegramSettings();
      setSettings(s);
      setChannelId(s.channel_id ?? "");
      setSellerChatId(s.seller_chat_id ?? "");
    } catch {
      setToast({ message: "Could not load your settings. Is the backend running?", kind: "error" });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!checkingAuth) load();
  }, [checkingAuth, load]);

  async function handleSave() {
    setSaving(true);
    setTestMsg(null);
    try {
      const update: Record<string, string> = {
        channel_id: channelId.trim(),
        seller_chat_id: sellerChatId.trim(),
      };
      if (botToken.trim()) update.bot_token = botToken.trim(); // only replace when typed
      const s = await saveTelegramSettings(update);
      setSettings(s);
      setBotToken("");
      setToast({ message: "Saved ✓", kind: "success" });
    } catch {
      setToast({ message: "Could not save. Please try again.", kind: "error" });
    } finally {
      setSaving(false);
    }
  }

  async function handleDisconnect() {
    setSaving(true);
    setTestMsg(null);
    try {
      const s = await saveTelegramSettings({ bot_token: "" });
      setSettings(s);
      setBotToken("");
      setToast({ message: "Bot disconnected.", kind: "success" });
    } catch {
      setToast({ message: "Could not disconnect.", kind: "error" });
    } finally {
      setSaving(false);
    }
  }

  async function handleTest() {
    setTesting(true);
    setTestMsg(null);
    try {
      const r = await testTelegramConnection();
      if (r.ok) {
        setTestMsg({
          ok: true,
          text: `Connected as ${r.bot}${r.channel ? ` → channel “${r.channel}”` : " (no channel set yet)"} ✓`,
        });
      } else {
        setTestMsg({ ok: false, text: r.detail ?? "Connection failed." });
      }
    } catch {
      setTestMsg({ ok: false, text: "Could not reach the backend to test." });
    } finally {
      setTesting(false);
    }
  }

  if (checkingAuth) return <p className="py-20 text-center kmuted">Loading…</p>;

  const connected = settings?.bot_token_set;

  return (
    <main className="mx-auto max-w-2xl px-4 py-8">
      <div className="mb-6 flex items-center justify-between">
        <Link href="/dashboard" className="text-sm font-medium text-yellow-300 hover:underline">
          ← Back to dashboard
        </Link>
      </div>

      <header className="mb-6">
        <h1 className="kbrand text-2xl font-extrabold">Telegram settings</h1>
        <p className="mt-1 text-sm kmuted">
          Connect your own Telegram bot and channel. Your listings publish, and your
          buyer chatbot runs, under <strong className="text-zinc-200">your</strong> bot.
        </p>
      </header>

      {loading ? (
        <p className="py-10 text-center kmuted">Loading…</p>
      ) : (
        <>
          {/* Connection form */}
          <div className="kcard mb-6 p-5">
            <div className="mb-4 flex items-center justify-between gap-2">
              <h2 className="text-lg font-semibold text-white">Your bot</h2>
              {connected ? (
                <span className="kpill kpill-available">Connected · {settings?.bot_token_hint}</span>
              ) : (
                <span className="kpill kpill-sold">Not connected</span>
              )}
            </div>

            <label className="mb-4 block text-sm">
              <span className="klabel">Bot token (from @BotFather)</span>
              <input
                type="password"
                value={botToken}
                onChange={(e) => setBotToken(e.target.value)}
                placeholder={connected ? "Connected — paste a new token to replace it" : "123456789:AA…"}
                className="kinput font-mono"
                autoComplete="off"
              />
              <span className="mt-1 block text-xs kfaint">
                Kept secret on the server — we never show it back to you.
              </span>
            </label>

            <label className="mb-4 block text-sm">
              <span className="klabel">Channel (where listings post)</span>
              <input
                value={channelId}
                onChange={(e) => setChannelId(e.target.value)}
                placeholder="@your_channel  (or -100123456789)"
                className="kinput"
              />
            </label>

            <label className="mb-4 block text-sm">
              <span className="klabel">Your Telegram chat id (for buyer alerts) — optional</span>
              <input
                value={sellerChatId}
                onChange={(e) => setSellerChatId(e.target.value)}
                placeholder="e.g. 6329340868 — message @userinfobot to get yours"
                className="kinput"
              />
              <span className="mt-1 block text-xs kfaint">
                When a buyer wants to buy, the chatbot alerts you here so you can take over the chat.
              </span>
            </label>

            <div className="mt-5 flex flex-wrap items-center gap-3">
              <button onClick={handleSave} disabled={saving} className="kbtn-primary">
                {saving ? "Saving…" : "Save settings"}
              </button>
              <button
                onClick={handleTest}
                disabled={testing || !connected}
                className="kbtn-ghost"
                title={connected ? "Check the saved token + channel" : "Save a bot token first"}
              >
                {testing ? "Testing…" : "Test connection"}
              </button>
              {connected && (
                <button onClick={handleDisconnect} disabled={saving} className="kbtn-danger ml-auto">
                  Disconnect bot
                </button>
              )}
            </div>

            {testMsg && (
              <p
                className={`mt-4 rounded-xl border p-3 text-sm ${
                  testMsg.ok
                    ? "border-emerald-400/40 bg-emerald-400/10 text-emerald-200"
                    : "border-rose-500/40 bg-rose-500/10 text-rose-300"
                }`}
              >
                {testMsg.text}
              </p>
            )}
          </div>

          {/* Quick setup guide (a fuller walkthrough comes in 11.3) */}
          <div className="kcard p-5">
            <h2 className="mb-3 text-lg font-semibold text-white">How to set up (3 steps)</h2>
            <ol className="space-y-2 text-sm kmuted">
              <li>
                <strong className="text-zinc-200">1.</strong> In Telegram, message{" "}
                <span className="text-yellow-300">@BotFather</span> → <em>/newbot</em> → follow the
                prompts. It gives you a <strong className="text-zinc-200">bot token</strong> — paste it above.
              </li>
              <li>
                <strong className="text-zinc-200">2.</strong> Open your channel → <em>Administrators</em> →{" "}
                <em>Add Admin</em> → add your bot (so it can post). Paste the channel’s{" "}
                <strong className="text-zinc-200">@username</strong> above.
              </li>
              <li>
                <strong className="text-zinc-200">3.</strong> Message{" "}
                <span className="text-yellow-300">@userinfobot</span> to get your own chat id, paste it
                above, then press <strong className="text-zinc-200">Test connection</strong>.
              </li>
            </ol>
          </div>
        </>
      )}

      <Toast message={toast?.message ?? null} kind={toast?.kind} onDone={() => setToast(null)} />
    </main>
  );
}
