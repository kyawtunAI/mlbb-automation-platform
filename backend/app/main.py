"""
main.py
-------
This is the heart of the backend. It creates the API and all its endpoints.

Endpoints in Phase 2:
  GET    /                    -> simple "is it alive?" message
  GET    /health             -> checks the database connection
  POST   /accounts           -> add a new account
  GET    /accounts           -> list ALL accounts
  GET    /accounts/available -> list ONLY Available accounts
  GET    /accounts/{id}      -> get one account
  PUT    /accounts/{id}      -> change an account's status

Run it with:  uvicorn app.main:app --reload
Then open:    http://127.0.0.1:8000/docs   (automatic test page!)
"""

import os
import re
import uuid
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import text, func

from .database import get_db, engine
from . import models, schemas, ocr, skins_reader, recall_reader, catalog, listing, telegram
from .auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
)

app = FastAPI(title="MLBB Account API", version="0.1.0")


def _ensure_schema() -> None:
    """Self-applying migration so existing databases gain new columns without a
    manual step. Safe to run every start (ADD COLUMN IF NOT EXISTS is a no-op if
    the column already exists). Fresh installs get these from 02-schema.sql."""
    stmts = [
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS telegram_bot_token TEXT",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS telegram_channel_id TEXT",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS telegram_seller_chat_id TEXT",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS telegram_contact TEXT",
    ]
    try:
        with engine.begin() as conn:
            for s in stmts:
                conn.execute(text(s))
    except Exception as exc:  # never block startup on a migration hiccup
        print(f"[schema] migration skipped: {exc}")


_ensure_schema()

# Which websites (browser origins) may call this API.
# Production is the Vercel frontend; localhost covers local development. Extra
# origins can be added via the CORS_ORIGINS env var (comma-separated) without a
# code change, and the regex allows Vercel *preview* deployments of this project.
_default_origins = [
    "https://mlbb-automation-platform.vercel.app",  # production frontend
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
_extra_origins = [o.strip() for o in (os.getenv("CORS_ORIGINS") or "").split(",") if o.strip()]
ALLOWED_ORIGINS = _default_origins + _extra_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    # Vercel preview deployments look like mlbb-automation-platform-<hash>.vercel.app
    allow_origin_regex=r"https://mlbb-automation-platform[\w-]*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)

# Folder where uploaded screenshots are saved.
# In the cloud (e.g. Railway) set UPLOAD_DIR to a PERSISTENT disk mount such as
# /data/uploads, so screenshots survive restarts and redeploys. Locally, if the
# env var is unset, we fall back to the project's own uploads/ folder.
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR") or (Path(__file__).resolve().parents[2] / "uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Make uploaded images viewable in the browser at http://.../uploads/<file>
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

# Recall-effect sample images, served at http://.../recall-images/<file>
RECALL_IMG_DIR = Path(__file__).resolve().parent / "data" / "recall_images"
RECALL_IMG_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/recall-images", StaticFiles(directory=str(RECALL_IMG_DIR)), name="recall-images")


@app.get("/")
def root():
    """A simple check that the API is running."""
    return {"message": "MLBB Account API is running"}


@app.get("/health")
def health(db: Session = Depends(get_db)):
    """Check that the database connection works."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


@app.get("/catalog/stats")
def catalog_stats():
    """How many skins / recall effects / heroes the catalog currently knows."""
    return catalog.stats()


@app.get("/catalog/recall")
def catalog_recall():
    """
    The recall-effect catalog, each with a SAMPLE IMAGE so buyers can see what
    the effect looks like (many buyers know the look, not the name).
    """
    out = []
    for e in catalog.load_recall():
        out.append(
            {
                "effect_name": e["effect_name"],
                "tier": e["tier"],
                "image_url": f"/recall-images/{e['image']}" if e.get("image") else None,
                "source_url": e.get("source_url"),
            }
        )
    return out


# ====================  LOGIN / SIGN UP  ====================

@app.post("/auth/register", response_model=schemas.UserOut, status_code=201)
def register(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    """Create a new seller account."""
    taken = (
        db.query(models.User)
        .filter(models.User.username == payload.username)
        .first()
    )
    if taken:
        raise HTTPException(status_code=400, detail="Username already taken")

    user = models.User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="seller",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/auth/login", response_model=schemas.Token)
def login(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    """Log in with username + password, and get a login token."""
    user = (
        db.query(models.User)
        .filter(models.User.username == payload.username)
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Wrong username or password")

    token = create_access_token(user.id)
    return {"access_token": token, "token_type": "bearer", "user": user}


@app.get("/auth/me", response_model=schemas.UserOut)
def me(current_user: models.User = Depends(get_current_user)):
    """Return the currently logged-in user."""
    return current_user


# ====================  TELEGRAM SETTINGS (Phase 11.2)  ====================
# Each seller connects their OWN bot + channel, so their publishing and chatbot
# run under their own Telegram bot. The bot token is a secret: we store it, use
# it server-side, but never send it back to the browser.

def _telegram_settings_out(user: models.User) -> schemas.TelegramSettingsOut:
    tok = (user.telegram_bot_token or "").strip()
    return schemas.TelegramSettingsOut(
        channel_id=user.telegram_channel_id or None,
        seller_chat_id=user.telegram_seller_chat_id or None,
        contact_username=user.telegram_contact or None,
        bot_token_set=bool(tok),
        bot_token_hint=("…" + tok[-4:]) if len(tok) >= 4 else None,
    )


def _norm_handle(value: Optional[str]) -> Optional[str]:
    """Normalise a Telegram @username: trim, drop a leading @ or t.me/ prefix,
    and store a clean '@name'. Empty -> None."""
    v = (value or "").strip()
    if not v:
        return None
    v = re.sub(r"^https?://t\.me/", "", v, flags=re.IGNORECASE)
    v = v.lstrip("@").strip()
    return ("@" + v) if v else None


@app.get("/settings/telegram", response_model=schemas.TelegramSettingsOut)
def get_telegram_settings(
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """The seller's own Telegram setup (never returns the raw bot token)."""
    return _telegram_settings_out(current_user)


@app.put("/settings/telegram", response_model=schemas.TelegramSettingsOut)
def save_telegram_settings(
    payload: schemas.TelegramSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Save the seller's Telegram setup. Only the fields actually sent are changed;
    sending an empty string clears that field (e.g. to disconnect the bot).
    """
    changes = payload.model_dump(exclude_unset=True)
    if "bot_token" in changes:
        current_user.telegram_bot_token = (changes["bot_token"] or "").strip() or None
    if "channel_id" in changes:
        current_user.telegram_channel_id = (changes["channel_id"] or "").strip() or None
    if "seller_chat_id" in changes:
        current_user.telegram_seller_chat_id = (changes["seller_chat_id"] or "").strip() or None
    if "contact_username" in changes:
        current_user.telegram_contact = _norm_handle(changes["contact_username"])
    db.commit()
    db.refresh(current_user)
    return _telegram_settings_out(current_user)


@app.post("/settings/telegram/test", response_model=schemas.TelegramTestResult)
def test_telegram_settings(
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Check the seller's saved bot token (and channel, if set) by calling Telegram's
    getMe / getChat. Tells them the bot's name and the channel title so they know
    the connection works before they rely on it.
    """
    token = (current_user.telegram_bot_token or "").strip()
    if not token:
        return schemas.TelegramTestResult(ok=False, detail="No bot token saved yet.")
    try:
        info = telegram.verify_bot(token, current_user.telegram_channel_id)
    except telegram.TelegramError as exc:
        return schemas.TelegramTestResult(ok=False, detail=str(exc))
    return schemas.TelegramTestResult(ok=True, bot=info["bot"], channel=info["channel"])


@app.post("/accounts", response_model=schemas.AccountOut, status_code=201)
def create_account(
    payload: schemas.AccountCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """Add a new MLBB account to the database (seller must be logged in)."""
    data = payload.model_dump()
    data["seller_id"] = current_user.id  # the account belongs to the logged-in seller
    account = models.Account(**data)
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def _owned_account(
    account_id: int,
    db: Session,
    current_user: models.User,
) -> models.Account:
    """Fetch an account that BELONGS to the logged-in seller, or 404.

    This is the heart of per-user data isolation (Phase 11.1): every per-account
    endpoint goes through here, so a seller can only ever read or change their
    OWN accounts. We answer 404 (not 403) for someone else's account so we don't
    even reveal that it exists.
    """
    account = db.get(models.Account, account_id)
    if account is None or account.seller_id != current_user.id:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@app.get("/accounts", response_model=List[schemas.AccountOut])
def list_accounts(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """List the logged-in seller's OWN finished accounts (drafts hidden)."""
    return (
        db.query(models.Account)
        .filter(
            models.Account.seller_id == current_user.id,
            models.Account.is_draft.is_(False),
        )
        .order_by(models.Account.id)
        .all()
    )


# NOTE: this must come BEFORE "/accounts/{account_id}" so the word
# "available" is not mistaken for an id.
@app.get("/accounts/available", response_model=List[schemas.AccountOut])
def list_available(db: Session = Depends(get_db)):
    """List ONLY accounts that are Available for sale."""
    return (
        db.query(models.Account)
        .filter(models.Account.status == "Available", models.Account.is_draft.is_(False))
        .order_by(models.Account.id)
        .all()
    )


@app.get("/accounts/{account_id}", response_model=schemas.AccountOut)
def get_account(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """Get the details of one of the seller's OWN accounts by its id."""
    return _owned_account(account_id, db, current_user)


@app.put("/accounts/{account_id}", response_model=schemas.AccountOut)
def update_account(
    account_id: int,
    payload: schemas.AccountUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Update an account (login required).

    Every field is optional. The website can send just {status} to change
    the status, OR send level/rank/collection_points to apply what the OCR
    read from a screenshot. Only the fields we send get changed.
    """
    account = _owned_account(account_id, db, current_user)

    # exclude_unset=True => only update the fields the website actually sent.
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(account, field, value)

    db.commit()
    db.refresh(account)
    return account


@app.delete("/accounts/{account_id}")
def delete_account(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Delete an account and everything attached to it (skins, recall effects,
    screenshots). We also remove the screenshot files from disk.
    """
    account = _owned_account(account_id, db, current_user)

    # Delete the screenshot files from disk first.
    for im in (
        db.query(models.Image).filter(models.Image.account_id == account_id).all()
    ):
        disk_path = UPLOAD_DIR / Path(im.file_path).name
        try:
            if disk_path.exists():
                disk_path.unlink()
        except OSError:
            pass

    # Deleting the account cascades to skins, images, listings, recall.
    db.delete(account)
    db.commit()
    return {"deleted": account_id}


# ====================  SCREENSHOTS / IMAGES  ====================

# Which file types we accept.
ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


@app.get("/accounts/{account_id}/images", response_model=List[schemas.ImageOut])
def list_images(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """List all screenshots uploaded for one of the seller's OWN accounts."""
    _owned_account(account_id, db, current_user)
    return (
        db.query(models.Image)
        .filter(models.Image.account_id == account_id)
        .order_by(models.Image.id)
        .all()
    )


@app.post(
    "/accounts/{account_id}/images",
    response_model=schemas.ImageOut,
    status_code=201,
)
async def upload_image(
    account_id: int,
    file: UploadFile = File(...),
    image_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """Upload one screenshot for an account, save it, and record it."""
    _owned_account(account_id, db, current_user)

    # Only allow image files.
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXT:
        ext = ".png"

    # Make a unique file name so uploads never overwrite each other.
    filename = f"{uuid.uuid4().hex}{ext}"
    destination = UPLOAD_DIR / filename

    contents = await file.read()
    with open(destination, "wb") as out:
        out.write(contents)

    image = models.Image(
        account_id=account_id,
        file_path=f"/uploads/{filename}",
        image_type=image_type,
    )
    db.add(image)
    db.commit()
    db.refresh(image)
    return image


@app.delete("/accounts/{account_id}/images/{image_id}")
def delete_image(
    account_id: int,
    image_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """Delete one screenshot: remove its file and its database row."""
    _owned_account(account_id, db, current_user)
    image = (
        db.query(models.Image)
        .filter(models.Image.id == image_id, models.Image.account_id == account_id)
        .first()
    )
    if image is None:
        raise HTTPException(status_code=404, detail="Screenshot not found")

    # Remove the file from disk (ignore if already gone).
    disk_path = UPLOAD_DIR / Path(image.file_path).name
    try:
        if disk_path.exists():
            disk_path.unlink()
    except OSError:
        pass

    db.delete(image)
    db.commit()
    return {"deleted": image_id}


def _account_image_paths(db: Session, account_id: int, image_id: Optional[int]) -> List[str]:
    """
    Return the real file paths of an account's screenshots.
    If image_id is given, just that one; otherwise ALL of them (so the seller can
    upload several screenshots and we read across all of them).
    """
    query = db.query(models.Image).filter(models.Image.account_id == account_id)
    if image_id is not None:
        images = query.filter(models.Image.id == image_id).all()
    else:
        images = query.order_by(models.Image.id).all()
    paths = []
    for im in images:
        disk_path = UPLOAD_DIR / Path(im.file_path).name
        if disk_path.exists():
            paths.append(str(disk_path))
    return paths


# ====================  OCR (read details from screenshots)  ====================

@app.post("/accounts/{account_id}/ocr", response_model=schemas.OCRResult)
def scan_account_screenshot(
    account_id: int,
    image_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Read the account details from the screenshots (login required). Reads across
    ALL uploaded screenshots (so the seller can upload the profile page, the
    collection page, etc.) and merges: collector level, collection points, skins
    owned/total, and the current rank. The seller checks and fixes before saving.
    """
    _owned_account(account_id, db, current_user)

    paths = _account_image_paths(db, account_id, image_id)
    if not paths:
        raise HTTPException(
            status_code=404, detail="No screenshot found. Upload a screenshot first."
        )

    try:
        fields = ocr.extract_account_fields_many(paths)
    except Exception as exc:  # keep the API alive even if OCR fails
        raise HTTPException(status_code=500, detail=f"Could not read the images: {exc}")

    return fields


# ====================  ACCOUNT SKINS (Phase 6)  ====================
# The skins an account owns. These will be filled in by reading the collection
# screenshots with OCR (text) and matching them against a skin catalog.
# (The old image-matching/CLIP approach was removed — the game already shows
#  skin names as text, so OCR is the right tool.)

@app.get("/accounts/{account_id}/skins", response_model=List[schemas.SkinOut])
def list_account_skins(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """List the skins the seller has CONFIRMED for their OWN account."""
    _owned_account(account_id, db, current_user)
    return (
        db.query(models.Skin)
        .filter(models.Skin.account_id == account_id)
        .order_by(models.Skin.id)
        .all()
    )


@app.post(
    "/accounts/{account_id}/skins",
    response_model=schemas.SkinOut,
    status_code=201,
)
def confirm_skin(
    account_id: int,
    payload: schemas.SkinConfirm,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Save a skin the seller CONFIRMED onto the account (step 6.6).
    verified = true means a human approved it, so the data is trustworthy.
    """
    _owned_account(account_id, db, current_user)

    skin = models.Skin(
        account_id=account_id,
        skin_name=payload.skin_name,
        hero_name=payload.hero_name,
        rarity=payload.rarity,
        verified=True,
    )
    db.add(skin)
    db.commit()
    db.refresh(skin)
    return skin


@app.post(
    "/accounts/{account_id}/read-skins",
    response_model=List[schemas.SkinConfirm],
)
def read_skins_from_screenshot(
    account_id: int,
    image_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Read the owned skins from a Collection screenshot (steps 6.4, 6.5).

    We OCR the screenshot, use the hero names as anchors to find each skin,
    and return the list for the seller to review. Nothing is saved yet.
    Tip: turn ON the in-game "Owned" filter first, so only owned skins show.
    """
    _owned_account(account_id, db, current_user)

    paths = _account_image_paths(db, account_id, image_id)
    if not paths:
        raise HTTPException(
            status_code=404, detail="No screenshot found. Upload one first."
        )

    # Read every screenshot and combine, removing duplicates.
    seen = set()
    found = []
    try:
        for p in paths:
            for r in skins_reader.read_skins(p):
                key = (r["skin_name"].strip().lower(), (r["hero_name"] or "").lower())
                if key in seen:
                    continue
                seen.add(key)
                found.append(r)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not read the images: {exc}")

    return found


@app.post(
    "/accounts/{account_id}/skins/bulk",
    response_model=List[schemas.SkinOut],
    status_code=201,
)
def bulk_add_skins(
    account_id: int,
    payload: schemas.BulkSkins,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Save many confirmed skins at once (step 6.6), skipping ones the account
    already has. Afterwards we update the account's skin_count to the total.
    """
    _owned_account(account_id, db, current_user)

    # Skins this account already has (avoid duplicates).
    existing = {
        (s.skin_name or "").strip().lower()
        for s in db.query(models.Skin)
        .filter(models.Skin.account_id == account_id)
        .all()
    }

    for item in payload.skins:
        name = (item.skin_name or "").strip()
        if not name or name.lower() in existing:
            continue
        db.add(
            models.Skin(
                account_id=account_id,
                skin_name=name,
                hero_name=item.hero_name,
                rarity=item.rarity,
                verified=True,
            )
        )
        existing.add(name.lower())

    db.commit()

    # Note: we do NOT change skin_count here. skin_count is the account's TOTAL
    # owned skins (read from the profile, e.g. 348); the list below is just the
    # individual skins the seller has catalogued so far.
    return (
        db.query(models.Skin)
        .filter(models.Skin.account_id == account_id)
        .order_by(models.Skin.id)
        .all()
    )


# ====================  RECALL EFFECTS (Phase 6)  ====================

@app.post(
    "/accounts/{account_id}/read-recall",
    response_model=List[schemas.RecallItem],
)
def read_recall_from_screenshot(
    account_id: int,
    image_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Read the recall effects shown on a screenshot (step 6.7) and return each one
    WITH its sample image, so the seller can see and pick the owned ones.
    Tip: turn on the in-game "Owned" filter first.
    """
    _owned_account(account_id, db, current_user)

    paths = _account_image_paths(db, account_id, image_id)
    if not paths:
        raise HTTPException(
            status_code=404, detail="No screenshot found. Upload one first."
        )

    # Read every screenshot and combine, removing duplicates.
    seen = set()
    found = []
    try:
        for p in paths:
            for r in recall_reader.read_recall(p):
                key = r["effect_name"].strip().lower()
                if key in seen:
                    continue
                seen.add(key)
                found.append(r)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not read the images: {exc}")

    return [
        schemas.RecallItem(
            effect_name=r["effect_name"],
            tier=r["tier"],
            image_url=f"/recall-images/{r['image']}" if r.get("image") else None,
        )
        for r in found
    ]


@app.get("/accounts/{account_id}/recall", response_model=List[schemas.RecallOut])
def list_account_recall(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """List the recall effects recorded for the seller's OWN account."""
    _owned_account(account_id, db, current_user)
    return (
        db.query(models.AccountRecall)
        .filter(models.AccountRecall.account_id == account_id)
        .order_by(models.AccountRecall.id)
        .all()
    )


@app.post(
    "/accounts/{account_id}/recall/bulk",
    response_model=List[schemas.RecallOut],
    status_code=201,
)
def bulk_add_recall(
    account_id: int,
    payload: schemas.BulkRecall,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """Save the recall effects the seller confirmed, skipping ones already saved."""
    _owned_account(account_id, db, current_user)

    existing = {
        (e.effect_name or "").strip().lower()
        for e in db.query(models.AccountRecall)
        .filter(models.AccountRecall.account_id == account_id)
        .all()
    }
    for item in payload.effects:
        name = (item.effect_name or "").strip()
        if not name or name.lower() in existing:
            continue
        db.add(
            models.AccountRecall(
                account_id=account_id,
                effect_name=name,
                tier=item.tier,
                image_url=item.image_url,
            )
        )
        existing.add(name.lower())
    db.commit()

    return (
        db.query(models.AccountRecall)
        .filter(models.AccountRecall.account_id == account_id)
        .order_by(models.AccountRecall.id)
        .all()
    )


# ====================  AI SALES LISTING (Phase 7)  ====================

def _latest_listing(db: Session, account_id: int) -> Optional[models.Listing]:
    """The most recent listing saved for this account (or None)."""
    return (
        db.query(models.Listing)
        .filter(models.Listing.account_id == account_id)
        .order_by(models.Listing.id.desc())
        .first()
    )


def _contact_line(user: models.User) -> Optional[str]:
    """The final line of a listing, so buyers know who to message: the seller's
    own Telegram @username and their bot's @username. Returns None when neither
    is set (then nothing is appended)."""
    seller = (user.telegram_contact or "").strip()
    bot = telegram.get_bot_username(user.telegram_bot_token)
    parts = []
    if seller:
        parts.append(f"Seller - {seller}")
    if bot:
        parts.append(f"Bot - {bot}")
    if not parts:
        return None
    return "📩 ဆက်သွယ်ရန် (Contact) — " + "  |  ".join(parts)


@app.post(
    "/accounts/{account_id}/listing/generate",
    response_model=schemas.ListingGenerated,
)
def generate_listing(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Write a Burmese sales post from this account's facts (rank, skins, recall,
    price). Uses Gemini when GEMINI_API_KEY is set, otherwise a built-in Burmese
    template. This does NOT save — the seller reviews/edits, then calls save.
    """
    account = _owned_account(account_id, db, current_user)

    skins = (
        db.query(models.Skin)
        .filter(models.Skin.account_id == account_id)
        .order_by(models.Skin.id)
        .all()
    )
    recall = (
        db.query(models.AccountRecall)
        .filter(models.AccountRecall.account_id == account_id)
        .order_by(models.AccountRecall.id)
        .all()
    )

    content, source = listing.generate_listing(
        account, skins, recall, contact=_contact_line(current_user)
    )
    return schemas.ListingGenerated(content=content, source=source)


@app.get("/accounts/{account_id}/listing", response_model=Optional[schemas.ListingOut])
def get_listing(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """Return the listing saved for the seller's OWN account, or null if none yet."""
    _owned_account(account_id, db, current_user)
    return _latest_listing(db, account_id)


@app.put("/accounts/{account_id}/listing", response_model=schemas.ListingOut)
def save_listing(
    account_id: int,
    payload: schemas.ListingSave,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Save (or update) the seller-approved listing text for this account. If one
    already exists we update it; otherwise we create it.
    """
    _owned_account(account_id, db, current_user)

    content = (payload.content or "").strip()
    if not content:
        raise HTTPException(status_code=400, detail="Listing text is empty.")

    row = _latest_listing(db, account_id)
    if row is None:
        row = models.Listing(
            account_id=account_id,
            language="my",
            content=content,
            status=payload.status or "draft",
            approved_by=current_user.id if payload.status == "approved" else None,
        )
        db.add(row)
    else:
        row.content = content
        if payload.status:
            row.status = payload.status
            if payload.status == "approved":
                row.approved_by = current_user.id
        row.updated_at = func.now()

    db.commit()
    db.refresh(row)
    return row


@app.post("/accounts/{account_id}/listing/publish")
def publish_listing(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Phase 8 — post the account's saved listing to Telegram, along with its
    screenshots. On success the listing is marked 'posted'. Phase 11.2: it posts
    with the SELLER'S OWN bot + channel (from Settings), falling back to the
    shared backend/.env config when the seller hasn't connected one yet.
    """
    _owned_account(account_id, db, current_user)

    row = _latest_listing(db, account_id)
    if row is None or not (row.content or "").strip():
        raise HTTPException(
            status_code=400, detail="Generate and approve a listing before publishing."
        )

    # Prefer the seller's own bot + channel; fall back to the shared .env config.
    token = (current_user.telegram_bot_token or "").strip() or None
    chat = (current_user.telegram_channel_id or "").strip() or None
    if not (token and chat) and not telegram.is_configured():
        raise HTTPException(
            status_code=400,
            detail="Telegram is not connected. Open Settings and connect your bot "
                   "token + channel, then try again.",
        )

    image_paths = _account_image_paths(db, account_id, None)
    try:
        result = telegram.publish(row.content, image_paths, token=token, chat=chat)
    except telegram.TelegramError as exc:
        # 502: we reached our code fine, but Telegram (an upstream service) failed.
        raise HTTPException(status_code=502, detail=str(exc))

    row.status = "posted"
    row.updated_at = func.now()
    db.commit()
    db.refresh(row)
    return {"ok": True, "photos": result.get("photos", 0), "status": row.status}
