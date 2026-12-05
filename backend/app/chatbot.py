"""
chatbot.py
----------
Phase 9 — the customer-facing Telegram chatbot.

In simple words:
  A buyer sends a question to our Telegram bot ("Do you have any Mythic
  accounts?", "Which one has the most Collector skins?"). The bot answers using
  ONLY our live database of accounts — it never makes up an account, a price, a
  rank or a skin, and it NEVER shows a Reserved or Sold account as available.

How it answers (grounded):
  1. Python reads the database and keeps ONLY accounts that are Available (and
     not a draft). This is the hard rule — Reserved/Sold never leave this file.
  2. We turn those real rows into a short "ACCOUNTS DATA" block.
  3. Gemini (the LLM) phrases a friendly Burmese reply using ONLY that block.
     If there is no Gemini key, a plain built-in summary is used instead.

How it runs:
  It LONG-POLLS Telegram (getUpdates), so no public URL / webhook is needed.
  Reuses the same bot as the publisher (TELEGRAM_BOT_TOKEN) unless a dedicated
  TELEGRAM_CUSTOMER_BOT_TOKEN is set. Start it from the backend/ folder:

      python -m app.chatbot
"""

import os
import time
from typing import List, Dict, Optional

from sqlalchemy.orm import Session

from . import models, telegram, listing
from .database import SessionLocal

# Telegram long-poll wait (seconds). getUpdates holds the connection open this
# long waiting for a message, which keeps the loop cheap and responsive.
POLL_TIMEOUT = 30

WELCOME = (
    "မင်္ဂလာပါ 👋 ကျွန်တော်တို့ဆိုင်မှာ ရနိုင်တဲ့ MLBB Account တွေအကြောင်း "
    "မေးမြန်းနိုင်ပါတယ်။\n\n"
    "ဥပမာ —\n"
    "• ဘယ် account တွေ ရနိုင်လဲ?\n"
    "• Mythic rank နဲ့ skin များတဲ့ account ရှိလား?\n"
    "• Collector skin အများဆုံး account က ဘယ်ဟာလဲ?"
)


# ---------------------------------------------------------------------------
# Database reads — the Available-only guardrail lives here.
# ---------------------------------------------------------------------------
def available_accounts(db: Session) -> List[models.Account]:
    """The ONLY accounts the bot may talk about: status 'Available' and NOT a
    draft. Reserved / Sold / unfinished accounts are never returned, so they can
    never reach the LLM or the customer."""
    return (
        db.query(models.Account)
        .filter(models.Account.status == "Available")
        .filter(models.Account.is_draft.is_(False))
        .order_by(models.Account.id)
        .all()
    )


def _tier_counts(db: Session, account_id: int) -> Dict[str, int]:
    """Count how many owned skins fall in each high-value bucket, by reading the
    badge our OCR stored. A skin can count in more than one bucket (e.g. a
    'Collector Titans' skin is both Collector and a Collaboration) — that's fine,
    they answer different buyer questions."""
    skins = db.query(models.Skin).filter(models.Skin.account_id == account_id).all()
    counts = {"Legend": 0, "Grand": 0, "Collector": 0, "Lucky Box": 0, "Epic": 0, "Collab": 0}
    for s in skins:
        b = (s.rarity or "").lower()
        if "legend" in b:
            counts["Legend"] += 1
        if "grand" in b:
            counts["Grand"] += 1
        if "collector" in b:
            counts["Collector"] += 1
        if "lucky box" in b:
            counts["Lucky Box"] += 1
        if "epic" in b:
            counts["Epic"] += 1
        if any(w in b for w in listing.COLLAB_WORDS):
            counts["Collab"] += 1
    return counts


def _price(account: models.Account) -> Optional[str]:
    p = getattr(account, "price", None)
    if p is None:
        return None
    return f"{int(p):,}" if p == int(p) else f"{p:,}"


def _account_block(db: Session, acc: models.Account) -> str:
    """One account's real facts as a short text block for the LLM context."""
    skins = db.query(models.Skin).filter(models.Skin.account_id == acc.id).all()
    premium, epics, epic_more = listing._select_skins(skins)
    counts = _tier_counts(db, acc.id)

    lines = [f'Account #{acc.id}: "{acc.title or "MLBB account"}"']
    if acc.rank:
        peak = f" (peak {acc.highest_rank})" if acc.highest_rank else ""
        lines.append(f"  Rank: {acc.rank}{peak}")
    if acc.collector_level:
        lines.append(f"  Collector level: {acc.collector_level}")
    if acc.skin_count is not None:
        total = f"/{acc.total_skins}" if acc.total_skins else ""
        lines.append(f"  Skins owned: {acc.skin_count}{total}")
    if acc.collection_points is not None:
        lines.append(f"  Collection points: {acc.collection_points:,}")
    # Tier counts (only the non-zero ones, so the LLM can answer "most Collector" etc.)
    nonzero = [f"{k} {v}" for k, v in counts.items() if v]
    if nonzero:
        lines.append("  Tier counts: " + ", ".join(nonzero))
    if premium:
        lines.append("  Notable skins: " + "; ".join(premium))
    if epics:
        extra = " (+ more)" if epic_more else ""
        lines.append(f"  Epic skins: {len(epics)} shown{extra}")
    price = _price(acc)
    if price:
        lines.append(f"  Price: {price} {acc.currency or 'MMK'}")
    if acc.notes:
        lines.append(f"  Notes: {acc.notes}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Answering a question
# ---------------------------------------------------------------------------
def _build_prompt(question: str, data_block: str) -> str:
    return (
        "You are a friendly sales assistant for a Mobile Legends: Bang Bang "
        "(MLBB) account shop in Myanmar. A customer is asking about accounts for "
        "sale.\n\n"
        "RULES (very important):\n"
        "- Use ONLY the ACCOUNTS DATA below. Every account listed there is "
        "currently AVAILABLE for sale.\n"
        "- NEVER invent an account, price, rank, skin, or number that is not in "
        "the data. Do not guess.\n"
        "- If the customer asks for something we do not have, say politely that we "
        "don't have it right now, and mention what IS available.\n"
        "- Refer to an account by its number and title (e.g. 'Account #3').\n"
        "- Reply in natural Burmese, but keep hero names, rank names, skin tiers "
        "and collaboration names in English.\n"
        "- Be concise and helpful. Add a few relevant emojis. End by inviting them "
        "to ask more or to message to buy.\n\n"
        f"ACCOUNTS DATA (the only accounts for sale):\n{data_block}\n\n"
        f"Customer question: {question}\n\n"
        "Write only the reply, no preamble."
    )


def _rule_answer(db: Session, accounts: List[models.Account]) -> str:
    """Plain built-in reply (used when there is no Gemini key or it fails). Lists
    the available accounts with their key facts — still only real data."""
    out = [f"🛒 ရနိုင်တဲ့ account {len(accounts)} ခု —", ""]
    for acc in accounts:
        counts = _tier_counts(db, acc.id)
        bits = []
        if acc.rank:
            bits.append(acc.rank)
        if acc.skin_count is not None:
            bits.append(f"{acc.skin_count} skins")
        hi = [f"{k} {v}" for k, v in counts.items() if v and k in ("Legend", "Collector", "Collab")]
        if hi:
            bits.append(", ".join(hi))
        price = _price(acc)
        head = f'#{acc.id} {acc.title or "MLBB account"}'
        out.append(f"• {head} — " + " | ".join(bits) + (f" — {price} {acc.currency or 'MMK'}" if price else ""))
    out.append("")
    out.append("📩 ဝယ်ယူလိုပါက / အသေးစိတ်သိလိုပါက message ပို့နိုင်ပါတယ် ✅")
    return "\n".join(out)


def answer(db: Session, question: str) -> str:
    """Produce a grounded answer to one customer question."""
    accounts = available_accounts(db)
    if not accounts:
        return (
            "အခုအချိန်မှာ ရောင်းစရာ account မရှိသေးပါဘူး 🙏 "
            "နောက်မှ ပြန်စစ်ပေးပါနော်။"
        )

    data_block = "\n\n".join(_account_block(db, acc) for acc in accounts)

    key = listing._api_key()
    if key:
        try:
            return listing._generate_gemini(_build_prompt(question, data_block), key)
        except Exception:
            pass  # fall back to the plain reply so the customer still gets an answer
    return _rule_answer(db, accounts)


# ---------------------------------------------------------------------------
# Telegram long-polling loop
# ---------------------------------------------------------------------------
def _token() -> Optional[str]:
    """Prefer a dedicated customer bot token; otherwise reuse the publisher bot."""
    tok = (os.getenv("TELEGRAM_CUSTOMER_BOT_TOKEN") or "").strip()
    if tok:
        return tok
    return telegram._config()[0]


def _handle_update(token: str, update: dict) -> None:
    # Only answer real chat messages (private DMs / groups). Ignore channel posts
    # so the bot never replies to our own listing posts in the channel.
    msg = update.get("message")
    if not msg:
        return
    text = (msg.get("text") or "").strip()
    chat = msg.get("chat") or {}
    chat_id = chat.get("id")
    if chat_id is None or not text:
        return

    if text.startswith("/start") or text.startswith("/help"):
        reply = WELCOME
    else:
        db = SessionLocal()
        try:
            reply = answer(db, text)
        except Exception as exc:  # never crash the loop on one bad message
            reply = "တစ်ခုခုမှားသွားပါတယ် 🙏 ထပ်မံကြိုးစားပေးပါ။"
            print(f"[chatbot] answer error: {exc}")
        finally:
            db.close()

    try:
        telegram._call("sendMessage", token, data={"chat_id": chat_id, "text": reply})
    except telegram.TelegramError as exc:
        print(f"[chatbot] sendMessage failed: {exc}")


def run() -> None:
    token = _token()
    if not token:
        raise SystemExit(
            "No bot token. Set TELEGRAM_BOT_TOKEN (or TELEGRAM_CUSTOMER_BOT_TOKEN) "
            "in backend/.env, then run again."
        )
    print("Customer chatbot running (long-polling Telegram). Press Ctrl+C to stop.")
    offset: Optional[int] = None
    while True:
        try:
            data = {"timeout": POLL_TIMEOUT}
            if offset is not None:
                data["offset"] = offset
            resp = telegram._call("getUpdates", token, data=data)
        except telegram.TelegramError as exc:
            print(f"[chatbot] getUpdates failed, retrying: {exc}")
            time.sleep(3)
            continue

        for update in resp.get("result", []):
            offset = update["update_id"] + 1
            _handle_update(token, update)


if __name__ == "__main__":
    run()
