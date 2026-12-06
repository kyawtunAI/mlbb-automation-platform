"""
chatbot.py
----------
Phase 9 — the customer-facing Telegram chatbot.

In simple words:
  A buyer messages our Telegram bot asking whether we have an account with a
  certain skin ("Paquito KOF account ရှိလား?"). The bot searches ONLY our live
  database of Available accounts:
    - If an account has that skin  -> it says yes and describes THAT one account.
    - If the buyer then asks for pictures -> it sends ALL of that account's
      screenshots.
    - If nothing matches -> it says we don't have it, and does NOT list the other
      accounts (no pushing our inventory).
    - If the buyer says they want to BUY, or the bot is not sure how to answer ->
      it tells the customer a human will help, and notifies the SELLER.

Guardrails (hard rules enforced in Python, never left to the AI):
    - Only accounts with status 'Available' and not a draft are ever used.
    - Reserved / Sold / draft accounts never reach the AI or the customer.

How it runs:
  It LONG-POLLS Telegram (getUpdates), so no public URL / webhook is needed.
  Reuses the same bot as the publisher (TELEGRAM_BOT_TOKEN) unless a dedicated
  TELEGRAM_CUSTOMER_BOT_TOKEN is set. Optional: TELEGRAM_SELLER_CHAT_ID — the
  seller's own Telegram id, where "wants to buy" / "needs help" alerts are sent
  (get it by messaging @userinfobot). Start it from the backend/ folder:

      python -m app.chatbot
"""

import os
import re
import json
import time
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from sqlalchemy.orm import Session

from . import models, telegram, listing
from .database import SessionLocal

# The backend's PUBLIC base URL, where uploaded screenshots are served
# (…/uploads/<file>). Set this on the cloud chatbot worker (e.g.
# PUBLIC_BASE_URL=https://your-backend.up.railway.app) so the bot can send photos
# BY URL — Telegram fetches them itself, so the worker needs no uploads disk and
# no Railway volume. Left unset (local dev), the bot reads the files from
# UPLOAD_DIR and uploads them directly (Telegram can't reach a localhost URL).
PUBLIC_BASE_URL = (os.getenv("PUBLIC_BASE_URL") or "").strip().rstrip("/")

# Where the uploaded screenshots live on disk (…/uploads), same as the backend.
# Honour the same UPLOAD_DIR env var the backend uses (local-dev fallback only).
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR") or (Path(__file__).resolve().parents[2] / "uploads"))

# Telegram long-poll wait (seconds).
POLL_TIMEOUT = 30
# Telegram allows at most 10 photos per media group.
MEDIA_GROUP_MAX = 10


# Phase 11.2 — run this chatbot for ONE seller. When CHATBOT_SELLER_ID is set,
# the bot uses THAT seller's own bot token + alert chat id and only ever talks
# about THAT seller's accounts, so every seller can run their own instance.
# Unset -> the original shared/global behaviour (one bot, all accounts).
def _seller_row():
    sid = (os.getenv("CHATBOT_SELLER_ID") or "").strip()
    if not sid:
        return None
    db = SessionLocal()
    try:
        return db.get(models.User, int(sid))
    except Exception:
        return None
    finally:
        db.close()


_SELLER = _seller_row()
SELLER_ID: Optional[int] = _SELLER.id if _SELLER else None

# Remember the last account each chat was shown, so "send pictures" after a
# search knows which account they mean. {chat_id: account_id}. In-memory only.
_last_account: Dict[int, int] = {}

# Buyer chats a human (the seller) is currently handling LIVE. While a buyer's
# chat id is in here, the bot stops auto-answering and just relays messages
# between the buyer and the seller, so the whole deal continues in the SAME
# chat — the buyer never leaves @mlbbselling_bot and never talks to a second
# account. In-memory only (cleared if the bot restarts).
_handoff: set = set()

# A short running transcript of each buyer's chat with the bot, so the seller
# can see what was already said before they take over. {chat_id: [(role, text)]}
# role is "buyer" / "bot" / "seller". Kept in memory only (cleared on restart;
# moves to the database in Phase 11). Capped so it can't grow forever.
_history: Dict[int, List[Tuple[str, str]]] = {}
HISTORY_MAX = 30


def _log(chat_id: int, role: str, text: str) -> None:
    """Remember one line of a buyer's conversation (newest kept, oldest dropped)."""
    if not text:
        return
    line = (role, text.strip())
    msgs = _history.setdefault(chat_id, [])
    msgs.append(line)
    if len(msgs) > HISTORY_MAX:
        del msgs[: len(msgs) - HISTORY_MAX]


def _transcript(chat_id: int, limit: int = 12) -> str:
    """Format the last few lines of a buyer's chat for the seller to read."""
    msgs = _history.get(chat_id) or []
    if not msgs:
        return "(အရင် စကားပြောထားတာ မရှိသေးပါ)"
    icon = {"buyer": "👤", "bot": "🤖", "seller": "🧑‍💼"}
    lines = [f"{icon.get(role, '•')} {text}" for role, text in msgs[-limit:]]
    return "\n".join(lines)


WELCOME = (
    "မင်္ဂလာပါ 👋 ဘယ် skin ပါတဲ့ account လိုချင်လဲ ပြောပြပေးပါ။\n\n"
    "ဥပမာ —\n"
    "• \"Paquito KOF ပါတဲ့ account ရှိလား?\"\n"
    "• \"Collector skin များတဲ့ account ရှိလား?\"\n\n"
    "ရှိရင် အဲ့ account ကို ပြပေးပြီး၊ \"ပုံ\" လို့ပြောရင် ပုံတွေ ပို့ပေးပါမယ် 📸"
)

# Shown to the SELLER (not customers) when they message the bot directly.
SELLER_HELP = (
    "👋 ဒါက Seller control ပါ။\n"
    "• Buyer တစ်ယောက် ဝယ်ချင်ရင် ဒီမှာ အကြောင်းကြားပါမယ်။\n"
    "• အဲ့ message ကို reply လုပ်ပြီး buyer နဲ့ တိုက်ရိုက် (တူညီတဲ့ chat ထဲမှာ) "
    "စကားပြောနိုင်ပါတယ် — သင်ရေးတာ bot က buyer ဆီ ပို့ပေးပါမယ်။\n"
    "• Buyer က bot နဲ့ အရင် ဘာတွေ ပြောခဲ့လဲ ကြည့်ချင်ရင် — အဲ့ message ကို reply လုပ်ပြီး "
    "/history ရိုက်ပါ (သို့) /history 12345 ။\n"
    "• ပြီးရင် buyer ရဲ့ message ကို reply လုပ်ပြီး /end ရိုက်ပါ — bot ပြန်စတင်ပါမယ်။"
)

# Burmese: price. Kept OUT of BUY_WORDS so "ဈေးဘယ်လောက်လဲ" is answered, not a handoff.

# Words that mean "send pictures" (Burmese + English).
PICTURE_WORDS = ("ပုံ", "ဓာတ်ပုံ", "ရုပ်ပုံ", "picture", "photo", "pic", "image", "screenshot")
# Words that mean "I want to buy" (price words are deliberately excluded).
BUY_WORDS = ("ဝယ်", "ယူမယ်", "order", "buy", "purchase")
# Generic query words to ignore when matching skins (the real skin/hero/collab
# terms are all in English, so this keeps matching precise).
_STOP = {
    "account", "accounts", "skin", "skins", "have", "has", "do", "does", "you",
    "your", "is", "are", "there", "the", "and", "or", "with", "any", "this",
    "that", "for", "got", "send", "me", "show", "please", "pls", "want", "need",
    "of", "to", "yes", "no", "hi", "hello", "ok", "okay",
}


# ---------------------------------------------------------------------------
# Database reads — the Available-only guardrail lives here.
# ---------------------------------------------------------------------------
def available_accounts(db: Session) -> List[models.Account]:
    """The ONLY accounts the bot may talk about: status 'Available' and NOT a
    draft. Reserved / Sold / unfinished accounts are never returned. When this
    instance is tied to one seller (CHATBOT_SELLER_ID), only THEIR accounts."""
    q = (
        db.query(models.Account)
        .filter(models.Account.status == "Available")
        .filter(models.Account.is_draft.is_(False))
    )
    if SELLER_ID is not None:
        q = q.filter(models.Account.seller_id == SELLER_ID)
    return q.order_by(models.Account.id).all()


def _is_sellable(acc: Optional[models.Account]) -> bool:
    return bool(acc and acc.status == "Available" and not acc.is_draft)


def _tier_counts(db: Session, account_id: int) -> Dict[str, int]:
    """Count owned skins per high-value bucket (a skin may count in more than
    one, e.g. 'Collector Titans' is both Collector and a Collaboration)."""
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
    """One account's real facts as a short text block (for the LLM / template)."""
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
# Keyword search — find the Available account that has the asked-for skin.
# ---------------------------------------------------------------------------
def _tokens(text: str) -> List[str]:
    """English/number terms worth matching against skin data (skins, heroes and
    collab names are stored in English, so Burmese filler words simply drop out)."""
    return [t for t in re.findall(r"[a-z0-9]+", (text or "").lower())
            if len(t) >= 2 and t not in _STOP]


def _find_by_keywords(db: Session, text: str) -> List[models.Account]:
    """Available accounts whose owned skins match the query terms, best first.
    Matches against each skin's hero, name and badge (e.g. 'Paquito', 'KOF')."""
    tokens = _tokens(text)
    if not tokens:
        return []
    scored: List[Tuple[int, models.Account]] = []
    for acc in available_accounts(db):
        skins = db.query(models.Skin).filter(models.Skin.account_id == acc.id).all()
        hay = " ".join(
            f"{s.hero_name or ''} {s.skin_name or ''} {s.rarity or ''}" for s in skins
        ).lower()
        hits = sum(1 for t in tokens if t in hay)
        if hits:
            scored.append((hits, acc))
    scored.sort(key=lambda x: (-x[0], x[1].id))
    return [acc for _, acc in scored]


# ---------------------------------------------------------------------------
# Replies
# ---------------------------------------------------------------------------
def _found_reply(db: Session, acc: models.Account, question: str) -> str:
    """Confirm we have the account and describe THIS ONE only (never others).
    Uses Gemini when a key is set, otherwise a plain Burmese template."""
    block = _account_block(db, acc)
    key = listing._api_key()
    if key:
        prompt = (
            "You are a friendly MLBB account shop assistant in Myanmar. The "
            "customer asked about a skin/account and we FOUND one matching account "
            "that is available. Reply in natural Burmese confirming we have it and "
            "briefly describing THIS ONE account. Keep hero names, skin names, "
            "tiers, collab names and ranks in English. Do NOT mention, list, or "
            "hint at any other account. Invite them to say 'ပုံ' to see pictures, "
            "or to buy. Use a few emojis. Reply only.\n\n"
            f"Account:\n{block}\n\nCustomer asked: {question}"
        )
        try:
            return listing._generate_gemini(prompt, key)
        except Exception:
            pass
    # Template fallback — still only this one account.
    counts = _tier_counts(db, acc.id)
    skins = db.query(models.Skin).filter(models.Skin.account_id == acc.id).all()
    premium, _epics, _more = listing._select_skins(skins)
    out = ["✅ ရှိပါတယ်! ဒီ account ကို ကြည့်ပါ 👇", ""]
    if acc.rank:
        peak = f" (peak {acc.highest_rank})" if acc.highest_rank else ""
        out.append(f"🏆 Rank — {acc.rank}{peak}")
    if acc.skin_count is not None:
        total = f"/{acc.total_skins}" if acc.total_skins else ""
        out.append(f"🎮 Skins — {acc.skin_count}{total}")
    if premium:
        out.append("🎨 Notable — " + "; ".join(premium[:8]))
    price = _price(acc)
    if price:
        out.append(f"💰 ဈေး — {price} {acc.currency or 'MMK'}")
    out.append("")
    out.append("📸 ပုံကြည့်ချင်ရင် \"ပုံ\" လို့ ပြောပါ။ ဝယ်ချင်ရင်လည်း ပြောနိုင်ပါတယ် ✅")
    return "\n".join(out)


NOT_FOUND = (
    "တောင်းပန်ပါတယ် 🙏 အခုအချိန်မှာ အဲ့ဒီ skin ပါတဲ့ account မရှိသေးပါဘူး။\n"
    "တခြား လိုချင်တဲ့ skin ရှိရင် ပြောပြပေးပါနော် ✨"
)
ASK_WHICH = (
    "ဘယ် account လဲဆိုတာ သိရအောင် — ပါတဲ့ skin နာမည်လေး ပြောပေးပါ 🙏\n"
    "ဥပမာ — \"Paquito KOF\" ၊ \"Collector skin\""
)
BUY_REPLY = (
    "ဝယ်ယူလိုတာ ကျေးဇူးတင်ပါတယ် 🙏 Seller ကို အကြောင်းကြားလိုက်ပါပြီ၊ "
    "ခဏစောင့်ပေးပါ — မကြာမီ ကိုယ်တိုင် ဆက်သွယ်ပေးပါလိမ့်မယ် ✅"
)
UNSURE_REPLY = (
    "ဒီမေးခွန်းကို Seller ကိုယ်တိုင် ဖြေပေးဖို့ အကြောင်းကြားလိုက်ပါပြီ 🙏 "
    "ခဏစောင့်ပေးပါနော်။"
)
NO_PHOTOS = "ဒီ account အတွက် ပုံ မတင်ရသေးပါ 🙏"


# ---------------------------------------------------------------------------
# Telegram senders
# ---------------------------------------------------------------------------
def _account_photo_paths(db: Session, account_id: int) -> List[Path]:
    imgs = db.query(models.Image).filter(models.Image.account_id == account_id).all()
    paths = [UPLOAD_DIR / Path(im.file_path).name for im in imgs]
    return [p for p in paths if p.exists()]


def _account_photo_urls(db: Session, account_id: int) -> List[str]:
    """Public https URLs of this account's screenshots (…/uploads/<file>), built
    from PUBLIC_BASE_URL. Used by the cloud worker so Telegram fetches the photos
    itself — no uploads disk needed. file_path is already a web path (/uploads/…)."""
    imgs = db.query(models.Image).filter(models.Image.account_id == account_id).all()
    return [f"{PUBLIC_BASE_URL}{im.file_path}" for im in imgs if im.file_path]


def _send_text(token: str, chat_id, text: str) -> None:
    try:
        telegram._call("sendMessage", token, data={"chat_id": chat_id, "text": text})
    except telegram.TelegramError as exc:
        print(f"[chatbot] sendMessage failed: {exc}")


def _send_photos(token: str, chat_id, paths: List[Path], caption: str) -> None:
    """Send every photo as albums of up to 10, caption on the first photo."""
    for start in range(0, len(paths), MEDIA_GROUP_MAX):
        chunk = paths[start:start + MEDIA_GROUP_MAX]
        media = []
        files = []
        for i, p in enumerate(chunk):
            name = f"photo{i}"
            item = {"type": "photo", "media": f"attach://{name}"}
            if i == 0 and start == 0 and caption:
                item["caption"] = caption
            media.append(item)
            files.append((name, p))
        try:
            telegram._call("sendMediaGroup", token,
                           fields={"chat_id": chat_id, "media": json.dumps(media)},
                           files=files)
        except telegram.TelegramError as exc:
            print(f"[chatbot] sendMediaGroup failed: {exc}")


def _send_photos_by_url(token: str, chat_id, urls: List[str], caption: str) -> None:
    """Same as _send_photos, but hands Telegram the photos' public URLs instead of
    uploading files. Telegram downloads them, so the worker needs no uploads disk."""
    for start in range(0, len(urls), MEDIA_GROUP_MAX):
        chunk = urls[start:start + MEDIA_GROUP_MAX]
        media = []
        for i, url in enumerate(chunk):
            item = {"type": "photo", "media": url}
            if i == 0 and start == 0 and caption:
                item["caption"] = caption
            media.append(item)
        try:
            telegram._call("sendMediaGroup", token,
                           data={"chat_id": chat_id, "media": media})
        except telegram.TelegramError as exc:
            print(f"[chatbot] sendMediaGroup (url) failed: {exc}")


def _seller_id() -> Optional[str]:
    """The seller's own Telegram id (where alerts go, and who can take over a
    chat). For a seller-scoped instance, THAT seller's saved id; otherwise the
    shared env value. Returns None when not configured."""
    if _SELLER and (_SELLER.telegram_seller_chat_id or "").strip():
        return _SELLER.telegram_seller_chat_id.strip()
    sid = (os.getenv("TELEGRAM_SELLER_CHAT_ID") or "").strip()
    return sid or None


def _seller_contact() -> Optional[str]:
    """The seller's public Telegram @username to hand a buyer when the bot can't
    answer. Seller-scoped instance uses THAT seller's saved @handle; otherwise the
    shared TELEGRAM_SELLER_CONTACT env value. Returns a clean '@name' or None."""
    raw = ""
    if _SELLER and (_SELLER.telegram_contact or "").strip():
        raw = _SELLER.telegram_contact.strip()
    else:
        raw = (os.getenv("TELEGRAM_SELLER_CONTACT") or "").strip()
    if not raw:
        return None
    raw = raw.lstrip("@").strip()
    return ("@" + raw) if raw else None


def _unsure_reply() -> str:
    """The 'a human will help' reply, with the seller's @username appended so the
    buyer can also reach a person directly for more detail."""
    contact = _seller_contact()
    if contact:
        return (
            UNSURE_REPLY
            + f"\n\nပိုမိုသိရှိလိုပါက {contact} ကို တိုက်ရိုက် ဆက်သွယ်နိုင်ပါတယ် 🙏"
        )
    return UNSURE_REPLY


def _notify_seller(token: str, text: str) -> bool:
    sid = _seller_id()
    if not sid:
        print("[chatbot] TELEGRAM_SELLER_CHAT_ID not set — cannot notify seller.")
        return False
    try:
        telegram._call("sendMessage", token, data={"chat_id": sid, "text": text})
        return True
    except telegram.TelegramError as exc:
        print(f"[chatbot] notify seller failed: {exc}")
        return False


def _handle_seller(token: str, msg: dict) -> None:
    """Messages FROM the seller's own chat. The seller takes over a buyer's chat
    by REPLYING to the forwarded buyer message (which carries a '[id:12345]'
    tag); the bot then sends the seller's words to that buyer, in the same chat.
    '/end' (as a reply, or '/end 12345') hands the chat back to the bot."""
    seller_chat = (msg.get("chat") or {}).get("id")
    text = (msg.get("text") or "").strip()
    reply = msg.get("reply_to_message") or {}
    target: Optional[int] = None
    m = re.search(r"\[id:(\d+)\]", reply.get("text") or "")
    if m:
        target = int(m.group(1))

    if text.startswith("/start") or text.startswith("/help"):
        _send_text(token, seller_chat, SELLER_HELP)
        return

    # Show the buyer <-> bot chat history (reply to a buyer msg, or /history 12345).
    if text.lower().startswith("/history"):
        mid = re.search(r"(\d+)", text)
        hid = int(mid.group(1)) if mid else target
        if hid is None and len(_handoff) == 1:
            hid = next(iter(_handoff))
        if hid is None:
            _send_text(
                token, seller_chat,
                "ℹ️ ဘယ် buyer ရဲ့ history လဲ မသိပါ — buyer message ကို reply လုပ်ပြီး "
                "/history ပြောပါ (သို့) /history 12345 ။",
            )
        else:
            _send_text(
                token, seller_chat,
                f"🗒️ Buyer [id:{hid}] နဲ့ bot ရဲ့ chat မှတ်တမ်း —\n\n{_transcript(hid, 20)}",
            )
        return

    # End a live chat -> bot resumes for that buyer.
    if text.lower().startswith("/end"):
        mid = re.search(r"(\d+)", text)
        tid = int(mid.group(1)) if mid else target
        if tid and tid in _handoff:
            _handoff.discard(tid)
            _send_text(token, tid, "ကျေးဇူးတင်ပါတယ် 🙏 နောက်ထပ် မေးစရာရှိရင် ဆက်မေးနိုင်ပါတယ်။")
            _send_text(token, seller_chat, f"✅ Buyer [id:{tid}] နဲ့ chat ပြီးပါပြီ — bot ပြန်စတင်ပါပြီ။")
        else:
            _send_text(token, seller_chat, "ℹ️ ဘယ် buyer လဲ မသိပါ — buyer message ကို reply လုပ်ပြီး /end ပြောပါ။")
        return

    # If no explicit target but exactly one chat is live, use that one.
    if target is None and len(_handoff) == 1:
        target = next(iter(_handoff))
    if target is None:
        _send_text(
            token, seller_chat,
            "ℹ️ ဘယ် buyer ဆီ ပို့ရမလဲ မသိပါ — buyer ရဲ့ message ကို reply လုပ်ပြီး ပြန်ဖြေပေးပါ 🙏",
        )
        return

    # Send the seller's words straight to the buyer, keep the chat live.
    _handoff.add(target)
    _log(target, "seller", text)
    _send_text(token, target, text)


def _who(msg: dict) -> str:
    frm = msg.get("from") or {}
    uname = frm.get("username")
    if uname:
        return f"@{uname}"
    name = (frm.get("first_name") or "").strip()
    return f"{name} (id {frm.get('id')})" if name else f"id {frm.get('id')}"


# ---------------------------------------------------------------------------
# Handle one incoming message
# ---------------------------------------------------------------------------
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

    # Seller's own messages -> relay controls, never treated as a customer query.
    sid = _seller_id()
    if sid and str(chat_id) == sid:
        _handle_seller(token, msg)
        return

    # From here on it's a buyer. Remember what they said so the seller can read
    # the conversation later (/history and the handoff alerts).
    _log(chat_id, "buyer", text)

    # A bot reply that is also remembered in the transcript.
    def reply(t: str) -> None:
        _log(chat_id, "bot", t)
        _send_text(token, chat_id, t)

    # A buyer whose chat the seller has taken over -> relay to the seller and
    # stay silent (the human is handling this chat now).
    if chat_id in _handoff:
        _notify_seller(token, f"💬 {_who(msg)} [id:{chat_id}]\n{text}")
        return

    low = text.lower()

    # 1) Greetings / help.
    if low in ("hi", "hello", "mingalaba", "mingala") or text.startswith(("/start", "/help")):
        reply(WELCOME)
        return

    db = SessionLocal()
    try:
        # 2) Wants to buy -> hand the chat to the seller (live), notify them.
        if any(w in low or w in text for w in BUY_WORDS):
            _handoff.add(chat_id)
            acc_id = _last_account.get(chat_id)
            acc_line = f"\nAccount: #{acc_id}" if acc_id else ""
            _notify_seller(
                token,
                f"🛎️ ဝယ်လိုသူ — {_who(msg)}\n[id:{chat_id}]{acc_line}\n\n"
                f"🗒️ အရင် ပြောခဲ့တာများ —\n{_transcript(chat_id)}\n\n"
                "↩️ ဒီ message ကို reply လုပ်ပြီး buyer နဲ့ တိုက်ရိုက် စကားပြောနိုင်ပါတယ်။ "
                "chat မှတ်တမ်းအပြည့်အစုံ /history ၊ ပြီးရင် /end ။",
            )
            reply(BUY_REPLY)
            return

        # 3) Asking for pictures.
        if any(w in low or w in text for w in PICTURE_WORDS):
            acc = None
            if _tokens(text):                       # named a skin in the same message
                matches = _find_by_keywords(db, text)
                acc = matches[0] if matches else None
                if not acc:
                    reply(NOT_FOUND)
                    return
            else:                                   # "send pictures" of the last shown
                last = _last_account.get(chat_id)
                cand = db.get(models.Account, last) if last else None
                acc = cand if _is_sellable(cand) else None
            if not acc:
                reply(ASK_WHICH)
                return
            _last_account[chat_id] = acc.id
            price = _price(acc)
            caption = f'📸 {acc.title or "MLBB account"}' + (f" — {price} {acc.currency or 'MMK'}" if price else "")
            if PUBLIC_BASE_URL:                      # cloud: send by public URL
                urls = _account_photo_urls(db, acc.id)
                if not urls:
                    reply(NO_PHOTOS)
                    return
                _send_photos_by_url(token, chat_id, urls, caption)
                n = len(urls)
            else:                                    # local dev: upload the files
                paths = _account_photo_paths(db, acc.id)
                if not paths:
                    reply(NO_PHOTOS)
                    return
                _send_photos(token, chat_id, paths, caption)
                n = len(paths)
            _log(chat_id, "bot", f"[📸 {acc.title or 'account'} #{acc.id} ရဲ့ ပုံ {n} ပုံ ပို့ပြီး]")
            return

        # 4) Otherwise: treat it as a skin/account search.
        toks = _tokens(text)
        if not toks:
            # Nothing we can match and not a clear request -> let a human handle it.
            _notify_seller(
                token,
                f"❓ ဖြေရခက်တဲ့ မေးခွန်း — {_who(msg)}\n[id:{chat_id}]\n\n"
                f"🗒️ အရင် ပြောခဲ့တာများ —\n{_transcript(chat_id)}\n\n"
                "↩️ reply လုပ်ပြီး ကိုယ်တိုင် ဖြေပေးနိုင်ပါတယ် (chat မှတ်တမ်းအပြည့်အစုံ /history)။",
            )
            reply(_unsure_reply())
            return
        matches = _find_by_keywords(db, text)
        if not matches:
            reply(NOT_FOUND)     # do NOT list other accounts
            return
        acc = matches[0]
        _last_account[chat_id] = acc.id
        reply(_found_reply(db, acc, text))
    except Exception as exc:  # never crash the loop on one bad message
        print(f"[chatbot] handler error: {exc}")
        _send_text(token, chat_id, "တစ်ခုခုမှားသွားပါတယ် 🙏 ထပ်မံကြိုးစားပေးပါ။")
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Long-polling loop
# ---------------------------------------------------------------------------
def _token() -> Optional[str]:
    """Which bot to run. For a seller-scoped instance, use THAT seller's own
    saved bot token; otherwise a dedicated customer bot token, else the shared
    publisher bot."""
    if _SELLER and (_SELLER.telegram_bot_token or "").strip():
        return _SELLER.telegram_bot_token.strip()
    tok = (os.getenv("TELEGRAM_CUSTOMER_BOT_TOKEN") or "").strip()
    if tok:
        return tok
    return telegram._config()[0]


def run() -> None:
    token = _token()
    if not token:
        raise SystemExit(
            "No bot token. Set TELEGRAM_BOT_TOKEN (or TELEGRAM_CUSTOMER_BOT_TOKEN) "
            "in backend/.env, then run again."
        )
    print("Customer chatbot running (long-polling Telegram). Press Ctrl+C to stop.", flush=True)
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
