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

from .database import get_db
from . import models, schemas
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
def update_account_status(
    account_id: int,
    payload: schemas.AccountStatusUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),  # must be logged in
):
    """Change an account's status to Available, Reserved, or Sold (login required)."""
    account = db.get(models.Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    account.status = payload.status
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
