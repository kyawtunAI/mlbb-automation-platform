"use client";

/**
 * page.tsx (home / landing)
 * -------------------------
 * A professional, animated marketing landing page for K-Era MLBB.
 * Entrance animations run on load (kfadeup); section content reveals on scroll
 * via an IntersectionObserver that toggles the `.kin` class on `.kreveal`
 * elements. All motion is CSS-based (no animation library) and respects
 * prefers-reduced-motion.
 */

import { useEffect, useRef, useState } from "react";
import Link from "next/link";

/* Reveal-on-scroll wrapper. */
function Reveal({
  children,
  className = "",
  delay = 0,
  as: Tag = "div",
}: {
  children: React.ReactNode;
  className?: string;
  delay?: number;
  as?: React.ElementType;
}) {
  return (
    <Tag
      data-reveal
      className={`kreveal ${className}`}
      style={{ transitionDelay: `${delay}ms` }}
    >
      {children}
    </Tag>
  );
}

const FEATURES = [
  {
    icon: "🖼️",
    title: "Automatic OCR reader",
    body: "Drop in account screenshots and the backend reads level, rank, peak rank and collection points — no manual typing.",
  },
  {
    icon: "🎨",
    title: "Owned-skin detection",
    body: "Computer vision matches your screenshots against a built-in catalog to list the exact skins and recall effects the account owns.",
  },
  {
    icon: "✨",
    title: "AI Burmese listings",
    body: "Gemini turns those real facts into a polished Burmese sales post in seconds, with a clean template fallback when offline.",
  },
  {
    icon: "📣",
    title: "One-click publishing",
    body: "Review, edit and publish the listing with its screenshots straight to your Telegram channel from the dashboard.",
  },
  {
    icon: "🤖",
    title: "24/7 customer chatbot",
    body: "A Telegram bot answers buyers from your live inventory — finds the skin they ask for, describes the account, sends photos.",
  },
  {
    icon: "👥",
    title: "Multi-seller by design",
    body: "Each seller connects their own bot; a supervisor runs one chatbot per seller, auto-starting and stopping as tokens change.",
  },
];

const STEPS = [
  { n: "01", title: "Upload", body: "Add account screenshots from the dashboard." },
  { n: "02", title: "Auto-read", body: "OCR + vision extract rank, stats and owned skins." },
  { n: "03", title: "Generate", body: "AI writes the Burmese listing — you review and edit." },
  { n: "04", title: "Sell", body: "Publish to Telegram; the bot handles buyers 24/7." },
];

const STACK = [
  "Next.js", "React 19", "Tailwind CSS", "FastAPI", "PostgreSQL",
  "Neon", "RapidOCR", "OpenCV", "Gemini", "Telegram Bot API", "Docker", "JWT Auth",
];

const STATS = [
  { value: "4 steps", label: "upload → sell" },
  { value: "1 bot", label: "per seller" },
  { value: "24/7", label: "auto replies" },
  { value: "မြန်မာ", label: "Burmese listings" },
];

export default function Home() {
  const [scrolled, setScrolled] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);

  /* Sticky-nav background on scroll. */
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  /* Reveal elements as they scroll into view. */
  useEffect(() => {
    const els = rootRef.current?.querySelectorAll<HTMLElement>("[data-reveal]");
    if (!els?.length) return;
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) {
            e.target.classList.add("kin");
            io.unobserve(e.target);
          }
        }
      },
      { threshold: 0.12, rootMargin: "0px 0px -8% 0px" }
    );
    els.forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, []);

  return (
    <div ref={rootRef} className="flex w-full flex-1 flex-col">
      {/* ===================== NAV ===================== */}
      <header
        className={`fixed inset-x-0 top-0 z-50 transition-all duration-300 ${
          scrolled
            ? "border-b border-white/10 bg-[#0c0d10]/80 backdrop-blur-xl"
            : "border-b border-transparent"
        }`}
      >
        <nav className="mx-auto flex w-full max-w-6xl items-center justify-between px-4 py-3">
          <Link href="/" className="flex items-center gap-2.5">
            <span className="klogo !h-9 !w-9 text-base">K</span>
            <span className="text-sm font-extrabold tracking-tight">
              <span className="kbrand">K-Era</span>{" "}
              <span className="text-white">MLBB</span>
            </span>
          </Link>

          <div className="hidden items-center gap-7 text-sm kmuted md:flex">
            <a href="#features" className="transition hover:text-yellow-300">Features</a>
            <a href="#how" className="transition hover:text-yellow-300">How it works</a>
            <a href="#stack" className="transition hover:text-yellow-300">Tech</a>
          </div>

          <div className="flex items-center gap-2">
            <Link href="/login" className="kbtn-ghost !px-4 !py-2">Log in</Link>
            <Link href="/signup" className="kbtn-primary !px-4 !py-2">Sign up</Link>
          </div>
        </nav>
      </header>

      {/* ===================== HERO ===================== */}
      <section className="relative overflow-hidden px-4 pb-20 pt-32 sm:pt-40">
        {/* animated aurora blobs */}
        <div
          className="kaurora"
          style={{ top: "-6rem", right: "-4rem", width: "28rem", height: "28rem", background: "rgba(250,204,21,0.22)" }}
          aria-hidden
        />
        <div
          className="kaurora"
          style={{ bottom: "-8rem", left: "-6rem", width: "26rem", height: "26rem", background: "rgba(245,158,11,0.16)", animationDelay: "-6s" }}
          aria-hidden
        />

        <div className="relative mx-auto grid w-full max-w-6xl items-center gap-12 lg:grid-cols-[1.05fr_0.95fr]">
          {/* Left — copy */}
          <div className="text-center lg:text-left">
            <span
              className="kfadeup kchip !border-[var(--border-glow)] !text-yellow-200"
              style={{ animationDelay: "0ms" }}
            >
              <span className="relative flex h-1.5 w-1.5">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-yellow-400 opacity-75" />
                <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-yellow-400" />
              </span>
              Live · MLBB AI Account Automation
            </span>

            <h1
              className="kfadeup mt-6 text-4xl font-extrabold leading-[1.05] sm:text-6xl"
              style={{ animationDelay: "90ms" }}
            >
              Sell Mobile Legends
              <br />
              accounts on <span className="kbrand-anim">autopilot</span>.
            </h1>

            <p
              className="kfadeup mx-auto mt-5 max-w-xl text-base kmuted sm:text-lg lg:mx-0"
              style={{ animationDelay: "180ms" }}
            >
              Upload screenshots and K-Era reads the account, detects owned skins,
              writes a Burmese sales post with AI, publishes to Telegram, and lets
              a bot answer buyers around the clock.
            </p>

            <div
              className="kfadeup mt-8 flex flex-wrap items-center justify-center gap-3 lg:justify-start"
              style={{ animationDelay: "270ms" }}
            >
              <Link href="/signup" className="kbtn-primary !px-7 !py-3 text-base">
                Get started free →
              </Link>
              <a href="#how" className="kbtn-ghost !px-7 !py-3 text-base">
                See how it works
              </a>
            </div>

            {/* stat strip */}
            <div
              className="kfadeup mt-12 grid max-w-lg grid-cols-4 gap-4 lg:mx-0"
              style={{ animationDelay: "360ms" }}
            >
              {STATS.map((s) => (
                <div key={s.label} className="text-center lg:text-left">
                  <div className="kbrand text-xl font-extrabold sm:text-2xl">{s.value}</div>
                  <div className="mt-0.5 text-[11px] kfaint">{s.label}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Right — floating product mock */}
          <div className="kfadeup relative mx-auto w-full max-w-md" style={{ animationDelay: "280ms" }}>
            <div className="kfloat">
              <div className="kcard-glow p-4">
                {/* mock window bar */}
                <div className="mb-3 flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-rose-400/70" />
                  <span className="h-2.5 w-2.5 rounded-full bg-yellow-400/80" />
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-400/70" />
                  <span className="ml-2 text-[11px] kfaint">listing preview</span>
                </div>

                {/* account summary */}
                <div className="kcard p-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="grid h-9 w-9 place-items-center rounded-lg bg-yellow-400/15 text-lg">🛡️</span>
                      <div>
                        <div className="text-sm font-semibold text-white">Mythic Glory · Lv. 120</div>
                        <div className="text-[11px] kfaint">Peak 1200 pts · 240 skins</div>
                      </div>
                    </div>
                    <span className="kpill kpill-available">Available</span>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {["Ling", "Fanny", "Gusion", "+237"].map((s) => (
                      <span key={s} className="kchip !py-0.5 !text-[11px]">{s}</span>
                    ))}
                  </div>
                </div>

                {/* AI caption */}
                <div className="mt-3 rounded-xl border border-white/10 bg-white/[0.03] p-3">
                  <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold text-yellow-300">
                    ✨ AI-generated caption
                  </div>
                  <p className="text-xs leading-relaxed kmuted">
                    🔥 Mythic Glory account — skin ၂၄၀+ ပါ၊ Ling &amp; Fanny
                    အပါအဝင် rare skin များနဲ့။ စိတ်ဝင်စားရင် DM 📩
                  </p>
                </div>

                {/* chat bubbles */}
                <div className="mt-3 space-y-2">
                  <div className="flex justify-end">
                    <div className="max-w-[80%] rounded-2xl rounded-br-sm bg-yellow-400/15 px-3 py-1.5 text-xs text-yellow-100">
                      Ling skin ရှိလား?
                    </div>
                  </div>
                  <div className="flex items-end gap-1.5">
                    <span className="grid h-5 w-5 place-items-center rounded-full bg-yellow-400/20 text-[10px]">🤖</span>
                    <div className="max-w-[80%] rounded-2xl rounded-bl-sm border border-white/10 bg-white/[0.04] px-3 py-1.5 text-xs kmuted">
                      ဟုတ်ကဲ့ — Ling &ldquo;Fulgent Star&rdquo; ပါဝင်ပါတယ် ✨
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* floating accent chips */}
            <div className="kfloat-slow absolute -left-5 top-10 hidden sm:block">
              <div className="kcard px-3 py-2 text-xs font-medium text-yellow-200">🖼️ OCR ✓</div>
            </div>
            <div className="kfloat-slow absolute -right-4 bottom-16 hidden sm:block" style={{ animationDelay: "-4s" }}>
              <div className="kcard px-3 py-2 text-xs font-medium text-yellow-200">🎨 Skins read</div>
            </div>
          </div>
        </div>
      </section>

      {/* ===================== FEATURES ===================== */}
      <section id="features" className="relative px-4 py-20">
        <div className="mx-auto w-full max-w-6xl">
          <Reveal className="mx-auto max-w-2xl text-center">
            <p className="text-[11px] font-semibold uppercase tracking-[0.3em] text-yellow-300/90">
              Everything in one place
            </p>
            <h2 className="mt-3 text-3xl font-extrabold sm:text-4xl">
              From screenshots to sold
            </h2>
            <p className="mt-4 kmuted">
              K-Era handles the tedious parts of reselling MLBB accounts so you can
              focus on closing deals.
            </p>
          </Reveal>

          <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f, i) => (
              <Reveal key={f.title} delay={(i % 3) * 90}>
                <div className="kcard klift h-full p-6">
                  <div className="grid h-12 w-12 place-items-center rounded-xl bg-yellow-400/12 text-2xl">
                    {f.icon}
                  </div>
                  <h3 className="mt-4 text-lg font-bold text-white">{f.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed kmuted">{f.body}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* ===================== HOW IT WORKS ===================== */}
      <section id="how" className="relative overflow-hidden px-4 py-20">
        <div
          className="kaurora"
          style={{ top: "20%", left: "50%", width: "30rem", height: "30rem", background: "rgba(245,158,11,0.10)", transform: "translateX(-50%)" }}
          aria-hidden
        />
        <div className="relative mx-auto w-full max-w-6xl">
          <Reveal className="mx-auto max-w-2xl text-center">
            <p className="text-[11px] font-semibold uppercase tracking-[0.3em] text-yellow-300/90">
              How it works
            </p>
            <h2 className="mt-3 text-3xl font-extrabold sm:text-4xl">
              Four steps, fully guided
            </h2>
          </Reveal>

          <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((s, i) => (
              <Reveal key={s.n} delay={i * 100}>
                <div className="kcard h-full p-6">
                  <div className="kbrand text-3xl font-black">{s.n}</div>
                  <h3 className="mt-3 text-lg font-bold text-white">{s.title}</h3>
                  <p className="mt-1.5 text-sm kmuted">{s.body}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* ===================== TECH STACK ===================== */}
      <section id="stack" className="px-4 py-20">
        <div className="mx-auto w-full max-w-4xl">
          <Reveal className="text-center">
            <p className="text-[11px] font-semibold uppercase tracking-[0.3em] text-yellow-300/90">
              Built with
            </p>
            <h2 className="mt-3 text-3xl font-extrabold sm:text-4xl">A modern, production stack</h2>
            <p className="mt-4 kmuted">
              Shipped end-to-end: a Next.js frontend on Vercel, a FastAPI + Docker
              backend on Railway, and a Neon cloud database.
            </p>
          </Reveal>

          <Reveal className="mt-10 flex flex-wrap justify-center gap-2.5" delay={120}>
            {STACK.map((t) => (
              <span key={t} className="kchip">{t}</span>
            ))}
          </Reveal>
        </div>
      </section>

      {/* ===================== CTA ===================== */}
      <section className="px-4 pb-24 pt-4">
        <Reveal className="mx-auto w-full max-w-4xl">
          <div className="kcard-glow relative overflow-hidden px-6 py-14 text-center sm:px-12">
            <div
              className="kaurora"
              style={{ top: "-30%", left: "50%", width: "24rem", height: "24rem", background: "rgba(250,204,21,0.18)", transform: "translateX(-50%)" }}
              aria-hidden
            />
            <div className="relative">
              <h2 className="text-3xl font-extrabold sm:text-4xl">
                Start selling smarter today
              </h2>
              <p className="mx-auto mt-4 max-w-lg kmuted">
                Create a free account, connect your Telegram bot, and let K-Era
                read, write and reply for you.
              </p>
              <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
                <Link href="/signup" className="kbtn-primary !px-8 !py-3 text-base">
                  Create free account →
                </Link>
                <Link href="/login" className="kbtn-ghost !px-8 !py-3 text-base">
                  Log in
                </Link>
              </div>
            </div>
          </div>
        </Reveal>
      </section>

      {/* ===================== FOOTER ===================== */}
      <footer className="border-t border-white/10 px-4 py-10">
        <div className="mx-auto flex w-full max-w-6xl flex-col items-center justify-between gap-4 text-sm sm:flex-row">
          <div className="flex items-center gap-2.5">
            <span className="klogo !h-8 !w-8 text-sm">K</span>
            <span className="font-bold">
              <span className="kbrand">K-Era</span> <span className="text-white">MLBB</span>
            </span>
          </div>
          <p className="kfaint">
            AI account automation for MLBB sellers · Built with Next.js, FastAPI &amp; Gemini
          </p>
          <div className="flex items-center gap-5 kmuted">
            <Link href="/login" className="transition hover:text-yellow-300">Log in</Link>
            <Link href="/signup" className="transition hover:text-yellow-300">Sign up</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
