"""
chatbot_supervisor.py
---------------------
Phase 12 — run the customer chatbot for EVERY seller at once (multi-user).

In simple words:
  Each seller signs up and saves their OWN @BotFather token in the app
  (Dashboard -> Settings -> Telegram). This supervisor watches the database and,
  for every seller who has a token, runs that seller's customer chatbot as its
  own child process (it reuses app.chatbot with CHATBOT_SELLER_ID). So:
    - A seller adds a token in the app  -> their bot starts within ~30s.
    - A seller changes their token/contact/alert-id -> their bot restarts.
    - A seller removes their token      -> their bot stops.
  One deployment serves all sellers, and each seller's bot only ever talks about
  THAT seller's own Available accounts.

Why child processes (not threads):
  app.chatbot keeps per-chat state in module-level variables and long-polls
  Telegram in a blocking loop. Giving each seller their own process keeps them
  fully isolated (one seller's crash never touches the others) and reuses the
  existing, tested bot code unchanged. Telegram also allows only ONE poller per
  bot token — exactly one process per seller token guarantees that.

Run it (this is the cloud worker's start command for multi-user mode):

      python -m app.chatbot_supervisor
"""

import os
import sys
import time
import signal
import subprocess
from typing import Dict, Tuple

from . import models
from .database import SessionLocal

# How often to re-check the database for added / changed / removed seller tokens.
RECONCILE_SECONDS = 30

# A seller's settings "fingerprint". If any part changes we restart their bot so
# it picks up the new token / alert-chat-id / contact.
#   (bot_token, seller_chat_id, contact_username)
Signature = Tuple[str, str, str]


def _seller_configs() -> Dict[int, Signature]:
    """Every seller who has a bot token saved -> their settings fingerprint.
    Read fresh from the database on each call."""
    db = SessionLocal()
    try:
        rows = (
            db.query(models.User)
            .filter(models.User.telegram_bot_token.isnot(None))
            .filter(models.User.telegram_bot_token != "")
            .all()
        )
        out: Dict[int, Signature] = {}
        for u in rows:
            token = (u.telegram_bot_token or "").strip()
            if not token:
                continue
            out[u.id] = (
                token,
                (u.telegram_seller_chat_id or "").strip(),
                (u.telegram_contact or "").strip(),
            )
        return out
    finally:
        db.close()


def _start_bot(seller_id: int) -> subprocess.Popen:
    """Launch one seller's chatbot as a child process, scoped to that seller via
    CHATBOT_SELLER_ID (app.chatbot reads its token/alert-id/contact from the DB)."""
    env = dict(os.environ, CHATBOT_SELLER_ID=str(seller_id))
    return subprocess.Popen([sys.executable, "-m", "app.chatbot"], env=env)


def _stop_bot(proc: subprocess.Popen) -> None:
    """Ask a child bot to stop; force-kill it if it does not exit in time."""
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def _reconcile(running: Dict[int, dict], configs: Dict[int, Signature]) -> list:
    """Make the set of child bots in `running` match `configs` (one round):
      - start a bot for a seller we are not running yet,
      - restart one whose settings changed or whose process has stopped,
      - stop one whose seller no longer has a token.
    `running` maps seller_id -> {"proc": Popen, "sig": Signature} and is mutated
    in place. Returns a list of (action, seller_id) for logging/testing."""
    actions = []
    for sid, sig in configs.items():
        cur = running.get(sid)
        if cur is None:
            running[sid] = {"proc": _start_bot(sid), "sig": sig}
            actions.append(("start", sid))
        elif cur["sig"] != sig:
            _stop_bot(cur["proc"])
            running[sid] = {"proc": _start_bot(sid), "sig": sig}
            actions.append(("restart-changed", sid))
        elif cur["proc"].poll() is not None:        # it had stopped/crashed
            running[sid] = {"proc": _start_bot(sid), "sig": sig}
            actions.append(("restart-stopped", sid))
    for sid in list(running):
        if sid not in configs:
            _stop_bot(running[sid]["proc"])
            del running[sid]
            actions.append(("stop", sid))
    return actions


def run() -> None:
    running: Dict[int, dict] = {}        # seller_id -> {"proc": Popen, "sig": Signature}
    stopping = {"flag": False}

    def _shutdown(signum, frame):
        stopping["flag"] = True

    # On Railway a redeploy sends SIGTERM; stop the child bots cleanly. (Ctrl+C
    # raises KeyboardInterrupt, handled by the finally below.)
    for _sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(_sig, _shutdown)
        except (ValueError, OSError):
            pass  # not in main thread / unsupported — Ctrl+C still works

    print(
        "Chatbot supervisor running — one bot per seller token. "
        f"Re-checking the database every {RECONCILE_SECONDS}s.",
        flush=True,
    )

    try:
        while not stopping["flag"]:
            try:
                configs = _seller_configs()
            except Exception as exc:  # DB hiccup — keep current bots, try again later
                print(f"[supervisor] database read failed, keeping current bots: {exc}", flush=True)
                configs = None

            if configs is not None:
                for action, sid in _reconcile(running, configs):
                    print(f"[supervisor] {action} bot for seller {sid}", flush=True)

            # Sleep in 1s slices so SIGTERM/Ctrl+C stops us promptly.
            for _ in range(RECONCILE_SECONDS):
                if stopping["flag"]:
                    break
                time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        if running:
            print("[supervisor] shutting down — stopping all seller bots.", flush=True)
        for info in running.values():
            _stop_bot(info["proc"])


if __name__ == "__main__":
    run()
