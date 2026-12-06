"""
telegram.py
-----------
Phase 8 — publish an approved sales listing to a Telegram channel.

In simple words:
  1. The seller approves a Burmese listing (Phase 7).
  2. They press "Publish to Telegram".
  3. We send the listing text + the account's screenshots to a Telegram channel
     using Telegram's Bot API.

Setup (done once, by the seller):
  - Create a bot with @BotFather in Telegram -> it gives a BOT TOKEN.
  - Add the bot to your channel as an ADMIN (so it can post).
  - Put these two lines in backend/.env:
        TELEGRAM_BOT_TOKEN=123456:ABC...        (from BotFather)
        TELEGRAM_CHAT_ID=@your_channel_username  (or the numeric id, e.g. -100123)

No extra Python packages are needed: we call the Bot API with the standard
library (urllib), the same way the Gemini call works.
"""

import os
import json
import mimetypes
import uuid
import urllib.request
import urllib.error
from pathlib import Path
from typing import List, Optional, Tuple

API_URL = "https://api.telegram.org/bot{token}/{method}"

# Telegram limits: a photo caption is max 1024 chars; a text message max 4096;
# a media group holds max 10 photos.
CAPTION_LIMIT = 1024
MESSAGE_LIMIT = 4096
MEDIA_GROUP_MAX = 10


class TelegramError(Exception):
    """Raised when Telegram is not configured or the API rejects our request."""


def _config() -> Tuple[Optional[str], Optional[str]]:
    """Read the bot token + target chat fresh each call (from .env/environment)."""
    token = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    chat = (os.getenv("TELEGRAM_CHAT_ID") or "").strip()
    return (token or None, chat or None)


def is_configured() -> bool:
    token, chat = _config()
    return bool(token and chat)


def _encode_multipart(fields: dict, files: List[Tuple[str, Path]]) -> Tuple[bytes, str]:
    """Build a multipart/form-data body (so we can upload the screenshot files).
    `fields` are plain text form fields; `files` are (field_name, path) pairs."""
    boundary = "----mlbb" + uuid.uuid4().hex
    crlf = b"\r\n"
    out = bytearray()
    for name, value in fields.items():
        out += b"--" + boundary.encode() + crlf
        out += f'Content-Disposition: form-data; name="{name}"'.encode() + crlf + crlf
        out += str(value).encode("utf-8") + crlf
    for name, path in files:
        ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        out += b"--" + boundary.encode() + crlf
        out += (
            f'Content-Disposition: form-data; name="{name}"; filename="{path.name}"'
        ).encode() + crlf
        out += f"Content-Type: {ctype}".encode() + crlf + crlf
        out += path.read_bytes() + crlf
    out += b"--" + boundary.encode() + b"--" + crlf
    return bytes(out), boundary


def _call(method: str, token: str, *, data: Optional[dict] = None,
          files: Optional[List[Tuple[str, Path]]] = None, fields: Optional[dict] = None) -> dict:
    """One Bot API call. Uses JSON when there are no files, multipart otherwise."""
    url = API_URL.format(token=token, method=method)
    if files:
        body, boundary = _encode_multipart(fields or {}, files)
        headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    else:
        body = json.dumps(data or {}).encode("utf-8")
        headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "ignore")
        try:
            detail = json.loads(detail).get("description", detail)
        except Exception:
            pass
        raise TelegramError(f"Telegram API error ({exc.code}): {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise TelegramError(f"Could not reach Telegram: {exc}") from exc
    if not result.get("ok"):
        raise TelegramError(f"Telegram rejected the post: {result.get('description')}")
    return result


def _send_message(token: str, chat: str, text: str) -> None:
    _call("sendMessage", token, data={"chat_id": chat, "text": text,
                                      "disable_web_page_preview": True})


def verify_bot(token: str, chat: Optional[str] = None) -> dict:
    """Check that a bot token works and (if given) that the bot can see the
    channel. Returns {"bot": "@name", "channel": "title" | None}. Used by the
    'Test connection' button so a seller knows their setup is correct before
    they rely on it. Raises TelegramError with a friendly message on failure."""
    token = (token or "").strip()
    if not token:
        raise TelegramError("No bot token given.")
    me = _call("getMe", token)
    bot_name = "@" + (me.get("result", {}).get("username") or "bot")

    channel_title = None
    chat = (chat or "").strip()
    if chat:
        try:
            info = _call("getChat", token, data={"chat_id": chat})
            channel_title = info.get("result", {}).get("title") or chat
        except TelegramError as exc:
            raise TelegramError(
                f"The bot {bot_name} can't see channel '{chat}'. Add it to the "
                f"channel as an admin, and check the channel id. ({exc})"
            )
    return {"bot": bot_name, "channel": channel_title}


def get_bot_username(token: Optional[str]) -> Optional[str]:
    """Return the bot's public @username (e.g. '@mlbbselling_bot') from its token,
    or None if the token is missing/invalid. Used to put the bot in a listing's
    contact line. Never raises — a failed lookup just means no bot handle."""
    token = (token or "").strip()
    if not token:
        return None
    try:
        me = _call("getMe", token)
        name = me.get("result", {}).get("username")
        return ("@" + name) if name else None
    except TelegramError:
        return None


def publish(
    text: str,
    image_paths: List[str],
    token: Optional[str] = None,
    chat: Optional[str] = None,
) -> dict:
    """
    Post the listing to a Telegram channel.
      - With screenshots: send them as a photo album (media group). The listing
        text rides as the caption on the first photo when it fits, otherwise it
        is sent as a follow-up message so nothing is truncated.
      - Without screenshots: just send the text.
    `token`/`chat` let the caller publish with a SPECIFIC seller's bot + channel
    (Phase 11.2); when omitted we fall back to the shared .env config.
    Returns {"ok": True, "photos": N}. Raises TelegramError on any problem.
    """
    if not (token and chat):
        env_token, env_chat = _config()
        token = token or env_token
        chat = chat or env_chat
    if not token or not chat:
        raise TelegramError(
            "Telegram is not set up yet. Connect your bot + channel in Settings "
            "(or add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to backend/.env)."
        )
    text = (text or "").strip()
    if not text:
        raise TelegramError("The listing text is empty.")

    # Keep only real image files, up to Telegram's per-album limit.
    paths = [Path(p) for p in image_paths]
    paths = [p for p in paths if p.exists()][:MEDIA_GROUP_MAX]

    if not paths:
        # No screenshots — send the text (split if it is very long).
        _send_message(token, chat, text[:MESSAGE_LIMIT])
        return {"ok": True, "photos": 0}

    caption_fits = len(text) <= CAPTION_LIMIT
    media = []
    files: List[Tuple[str, Path]] = []
    for i, p in enumerate(paths):
        name = f"photo{i}"
        item = {"type": "photo", "media": f"attach://{name}"}
        if i == 0 and caption_fits:
            item["caption"] = text
        media.append(item)
        files.append((name, p))

    _call("sendMediaGroup", token,
          fields={"chat_id": chat, "media": json.dumps(media)}, files=files)

    # If the text was too long for a caption, send it as its own message.
    if not caption_fits:
        _send_message(token, chat, text[:MESSAGE_LIMIT])

    return {"ok": True, "photos": len(paths)}
