"use client";

/**
 * TelegramGuide.tsx
 * -----------------
 * Phase 11.3 — the in-app onboarding guide.
 * A friendly, step-by-step walkthrough so a non-technical seller can create a
 * Telegram bot with @BotFather, add it to their channel, and find the ids they
 * need — on their own. Each step has a plain-English line and a short Burmese
 * line (the sellers are Burmese), plus the exact thing to tap or type.
 *
 * It is collapsible: open by default until the seller is connected, then it
 * tucks away so the Settings page stays tidy.
 */

import { useState } from "react";

function CopyChip({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          setCopied(true);
          setTimeout(() => setCopied(false), 1500);
        } catch {
          /* clipboard may be blocked; ignore */
        }
      }}
      className="inline-flex items-center gap-1 rounded-md border border-white/15 bg-white/5 px-2 py-0.5 font-mono text-xs text-yellow-200 hover:border-yellow-400/40"
      title="Copy"
    >
      {text} <span className="text-[10px] kfaint">{copied ? "copied ✓" : "copy"}</span>
    </button>
  );
}

function TgLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="font-semibold text-yellow-300 underline decoration-yellow-300/40 underline-offset-2 hover:decoration-yellow-300"
    >
      {children}
    </a>
  );
}

type Step = {
  en: React.ReactNode;
  my: string;
};

const STEPS: Step[] = [
  {
    en: (
      <>
        Open <TgLink href="https://t.me/BotFather">@BotFather</TgLink> in Telegram and send{" "}
        <CopyChip text="/newbot" />. Give it a name and a username (must end in{" "}
        <span className="font-mono text-zinc-200">bot</span>). It replies with a{" "}
        <strong className="text-zinc-200">bot token</strong> like{" "}
        <span className="font-mono text-zinc-300">123456:AA…</span>.
      </>
    ),
    my: "Telegram မှာ @BotFather ကို ဖွင့်ပြီး /newbot ပို့ပါ။ နာမည်နဲ့ username (bot နဲ့ဆုံးရမယ်) ပေးပါ။ သူက bot token ပြန်ပေးပါလိမ့်မယ်။",
  },
  {
    en: (
      <>
        Copy that token and paste it into the{" "}
        <strong className="text-zinc-200">Bot token</strong> box above. Keep it private —
        anyone with it can control your bot.
      </>
    ),
    my: "အဲ့ token ကို ကူးယူပြီး အပေါ်က “Bot token” ကွက်ထဲ ထည့်ပါ။ လျှို့ဝှက်ထားပါ — token ရှိသူတိုင်း bot ကို ထိန်းချုပ်နိုင်ပါတယ်။",
  },
  {
    en: (
      <>
        Open your channel → <em>Edit</em> → <em>Administrators</em> → <em>Add Admin</em> and add
        your new bot, with permission to <strong className="text-zinc-200">post messages</strong>.
        Then paste the channel’s <strong className="text-zinc-200">@username</strong> into the
        Channel box.
      </>
    ),
    my: "သင့် channel ကို ဖွင့် → Administrators → Add Admin မှာ bot ကို ထည့်ပါ (post လုပ်ခွင့်ပေးပါ)။ ပြီးရင် channel ရဲ့ @username ကို “Channel” ကွက်ထဲ ထည့်ပါ။",
  },
  {
    en: (
      <>
        Message <TgLink href="https://t.me/userinfobot">@userinfobot</TgLink> — it replies with
        your numeric <strong className="text-zinc-200">chat id</strong>. Paste it into the{" "}
        <strong className="text-zinc-200">chat id</strong> box so buyer alerts reach you.
      </>
    ),
    my: "@userinfobot ကို message ပို့ပါ — သူက သင့် chat id (ဂဏန်း) ပြန်ပေးပါတယ်။ ဝယ်သူ alert တွေ ရောက်ဖို့ “chat id” ကွက်ထဲ ထည့်ပါ။",
  },
  {
    en: (
      <>
        Press <strong className="text-zinc-200">Save settings</strong>, then{" "}
        <strong className="text-zinc-200">Test connection</strong>. If it shows your bot and
        channel name, you’re ready to publish 🎉
      </>
    ),
    my: "“Save settings” နှိပ်ပြီး “Test connection” နှိပ်ပါ။ bot နဲ့ channel နာမည် ပေါ်ရင် အဆင်သင့်ပါပြီ 🎉",
  },
];

export default function TelegramGuide({ connected }: { connected?: boolean }) {
  const [open, setOpen] = useState(!connected);

  return (
    <div className="kcard p-5">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between gap-2 text-left"
      >
        <h2 className="text-lg font-semibold text-white">
          📖 How to connect your bot
          <span className="ml-2 align-middle text-xs font-normal kfaint">
            step-by-step · bot ချိတ်ဆက်နည်း
          </span>
        </h2>
        <span className="shrink-0 text-sm text-yellow-300">{open ? "Hide ▲" : "Show ▼"}</span>
      </button>

      {open && (
        <>
          <p className="mt-2 mb-4 text-sm kmuted">
            About 3 minutes, all inside Telegram — no coding.{" "}
            <span className="kfaint">၃ မိနစ်လောက်၊ Telegram ထဲမှာပဲ လုပ်လို့ရပါတယ်။</span>
          </p>

          <ol className="space-y-4">
            {STEPS.map((s, i) => (
              <li key={i} className="flex gap-3">
                <span
                  className="mt-0.5 inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-black"
                  style={{ backgroundImage: "linear-gradient(135deg,#fde047,#f59e0b)", color: "#15160f" }}
                >
                  {i + 1}
                </span>
                <div className="min-w-0">
                  <p className="text-sm leading-relaxed text-zinc-100">{s.en}</p>
                  <p className="mt-1 text-sm leading-relaxed kmuted">{s.my}</p>
                </div>
              </li>
            ))}
          </ol>

          <div className="mt-5 rounded-xl border border-yellow-400/25 bg-yellow-400/[0.06] p-3 text-xs kmuted">
            <strong className="text-yellow-200">Tip:</strong> the bot must be an{" "}
            <strong className="text-zinc-200">admin of your channel</strong> or it can’t post. For a
            private channel, use the numeric id (starts with <span className="font-mono">-100</span>)
            instead of an @username.
            <br />
            <span className="kfaint">
              သတိ — bot ကို channel ရဲ့ admin မလုပ်ထားရင် post မတင်နိုင်ပါ။
            </span>
          </div>
        </>
      )}
    </div>
  );
}
