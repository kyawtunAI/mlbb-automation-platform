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

import uuid
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import text

from fastapi import Form
from .database import get_db
from . import models, schemas, ocr, vision
from .auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
)

app = FastAPI(title="MLBB Account API", version="0.1.0")

# Allow the website (Next.js) to call this API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # for development only; we will tighten this later
    allow_methods=["*"],
    allow_headers=["*"],
)

# Folder where uploaded screenshots are saved (the project's uploads/ folder).
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Make uploaded images viewable in the browser at http://.../uploads/<file>
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")


@app.get("/")
def root():
    """A simple check that the API is running."""
    return {"message": "MLBB Account API is running"}


@app.get("/health")
def health(db: Session = Depends(get_db)):
    """Check that the database connection works."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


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


@app.get("/accounts", response_model=List[schemas.AccountOut])
def list_accounts(db: Session = Depends(get_db)):
    """List every account (Available, Reserved, and Sold)."""
    return db.query(models.Account).order_by(models.Account.id).all()


# NOTE: this must come BEFORE "/accounts/{account_id}" so the word
# "available" is not mistaken for an id.
@app.get("/accounts/available", response_model=List[schemas.AccountOut])
def list_available(db: Session = Depends(get_db)):
    """List ONLY accounts that are Available for sale."""
    return (
        db.query(models.Account)
        .filter(models.Account.status == "Available")
        .order_by(models.Account.id)
        .all()
    )


@app.get("/accounts/{account_id}", response_model=schemas.AccountOut)
def get_account(account_id: int, db: Session = Depends(get_db)):
    """Get the details of one account by its id."""
    account = db.get(models.Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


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
    account = db.get(models.Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    # exclude_unset=True => only update the fields the website actually sent.
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(account, field, value)

    db.commit()
    db.refresh(account)
    return account


# ====================  SCREENSHOTS / IMAGES  ====================

# Which file types we accept.
ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


@app.get("/accounts/{account_id}/images", response_model=List[schemas.ImageOut])
def list_images(account_id: int, db: Session = Depends(get_db)):
    """List all screenshots uploaded for one account."""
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
    account = db.get(models.Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")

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


# ====================  OCR (read text from a screenshot)  ====================

@app.post("/accounts/{account_id}/ocr", response_model=schemas.OCRResult)
def scan_account_screenshot(
    account_id: int,
    image_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Read text from one of the account's screenshots (login required).

    If image_id is given, we scan THAT screenshot.
    Otherwise we scan the MOST RECENT screenshot for the account.
    We return our best guesses for level, rank, and collection points,
    plus the raw text, so the seller can check and fix them.
    """
    account = db.get(models.Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")

    # Pick which screenshot to read.
    query = db.query(models.Image).filter(models.Image.account_id == account_id)
    if image_id is not None:
        image = query.filter(models.Image.id == image_id).first()
    else:
        image = query.order_by(models.Image.id.desc()).first()

    if image is None:
        raise HTTPException(
            status_code=404,
            detail="No screenshot found. Upload a screenshot first.",
        )

    # Turn "/uploads/abc.png" into the real file path on this computer.
    filename = Path(image.file_path).name
    disk_path = UPLOAD_DIR / filename
    if not disk_path.exists():
        raise HTTPException(status_code=404, detail="Screenshot file is missing")

    try:
        fields = ocr.extract_account_fields(str(disk_path))
    except Exception as exc:  # keep the API alive even if OCR fails
        raise HTTPException(status_code=500, detail=f"Could not read the image: {exc}")

    return fields


# ====================  SKIN RECOGNITION (Phase 6)  ====================

def _save_upload(file: UploadFile, contents: bytes) -> str:
    """Save an uploaded image to the uploads folder and return its web path."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXT:
        ext = ".png"
    filename = f"{uuid.uuid4().hex}{ext}"
    with open(UPLOAD_DIR / filename, "wb") as out:
        out.write(contents)
    return f"/uploads/{filename}"


@app.post("/skins/library", response_model=schemas.SkinLibraryItem, status_code=201)
async def add_reference_skin(
    skin_name: str = Form(...),
    hero_name: Optional[str] = Form(None),
    rarity: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Add ONE known skin to the reference library (step 6.7).

    We save the picture, make its AI fingerprint, and store both. This is
    how the library grows — no retraining, just more rows.
    """
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed")

    contents = await file.read()
    web_path = _save_upload(file, contents)
    disk_path = UPLOAD_DIR / Path(web_path).name

    try:
        vector = vision.embed_image(str(disk_path))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not read the image: {exc}")

    row = db.execute(
        text(
            """
            INSERT INTO skin_library (skin_name, hero_name, rarity, file_path, embedding)
            VALUES (:n, :h, :r, :f, CAST(:e AS vector))
            RETURNING id, skin_name, hero_name, rarity, created_at
            """
        ),
        {
            "n": skin_name,
            "h": hero_name,
            "r": rarity,
            "f": web_path,
            "e": vision.to_pgvector(vector),
        },
    ).mappings().first()
    db.commit()
    return row


@app.get("/skins/library", response_model=List[schemas.SkinLibraryItem])
def list_reference_skins(db: Session = Depends(get_db)):
    """List every known skin in the reference library."""
    rows = db.execute(
        text(
            "SELECT id, skin_name, hero_name, rarity, created_at "
            "FROM skin_library ORDER BY id"
        )
    ).mappings().all()
    return list(rows)


@app.post(
    "/accounts/{account_id}/detect-skins",
    response_model=schemas.SkinDetectResult,
)
def detect_skins(
    account_id: int,
    image_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """
    Look at one of the account's screenshots and GUESS which skins it shows
    (steps 6.4, 6.5). We return the top 5 closest matches from the library;
    the seller confirms the right one next.
    """
    account = db.get(models.Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")

    query = db.query(models.Image).filter(models.Image.account_id == account_id)
    image = (
        query.filter(models.Image.id == image_id).first()
        if image_id is not None
        else query.order_by(models.Image.id.desc()).first()
    )
    if image is None:
        raise HTTPException(
            status_code=404, detail="No screenshot found. Upload one first."
        )

    disk_path = UPLOAD_DIR / Path(image.file_path).name
    if not disk_path.exists():
        raise HTTPException(status_code=404, detail="Screenshot file is missing")

    try:
        vector = vision.embed_image(str(disk_path))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not read the image: {exc}")

    rows = db.execute(
        text(
            """
            SELECT skin_name, hero_name, rarity,
                   1 - (embedding <=> CAST(:q AS vector)) AS score
            FROM skin_library
            ORDER BY embedding <=> CAST(:q AS vector)
            LIMIT 5
            """
        ),
        {"q": vision.to_pgvector(vector)},
    ).mappings().all()

    matches = [
        schemas.SkinMatch(
            skin_name=r["skin_name"],
            hero_name=r["hero_name"],
            rarity=r["rarity"],
            score=round(float(r["score"]), 4),
        )
        for r in rows
    ]
    return schemas.SkinDetectResult(image_id=image.id, matches=matches)


@app.get("/accounts/{account_id}/skins", response_model=List[schemas.SkinOut])
def list_account_skins(account_id: int, db: Session = Depends(get_db)):
    """List the skins the seller has CONFIRMED for this account."""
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
    account = db.get(models.Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")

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
