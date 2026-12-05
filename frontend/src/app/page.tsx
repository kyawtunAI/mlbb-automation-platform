/**
 * page.tsx (home)
 * ---------------
 * A futuristic welcome / landing screen with calls to log in or sign up.
 */

import Link from "next/link";

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col items-center justify-center px-4 py-20 text-center">
      <span className="klogo mb-6 !h-16 !w-16 text-2xl">K</span>

      <p className="mb-3 text-[11px] font-semibold uppercase tracking-[0.35em] kmuted">
        MLBB AI Account Automation
      </p>
      <h1 className="text-4xl font-extrabold sm:text-6xl">
        <span className="kbrand">K-Era</span>{" "}
        <span className="text-white">MLBB</span>
      </h1>
      <p className="mt-5 max-w-xl text-base kmuted sm:text-lg">
        Upload screenshots, auto-read account details &amp; skins, generate a
        Burmese sales post with AI, publish to Telegram, and let the bot answer
        buyers — all in one place.
      </p>

      <div className="mt-9 flex flex-wrap items-center justify-center gap-3">
        <Link href="/login" className="kbtn-primary !px-7 !py-3 text-base">
          Log in
        </Link>
        <Link href="/signup" className="kbtn-ghost !px-7 !py-3 text-base">
          Sign up
        </Link>
      </div>

      {/* Feature strip */}
      <div className="mt-14 grid w-full grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          { icon: "🖼️", label: "OCR reader" },
          { icon: "🎨", label: "Skin detect" },
          { icon: "✨", label: "AI listing" },
          { icon: "🤖", label: "Telegram bot" },
        ].map((f) => (
          <div key={f.label} className="kcard px-3 py-4">
            <div className="text-2xl">{f.icon}</div>
            <div className="mt-1.5 text-xs font-medium kmuted">{f.label}</div>
          </div>
        ))}
      </div>
    </main>
  );
}
