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

from typing import List
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

from .database import get_db
from . import models, schemas

app = FastAPI(title="MLBB Account API", version="0.1.0")

# Allow the website (Next.js) to call this API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # for development only; we will tighten this later
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    """A simple check that the API is running."""
    return {"message": "MLBB Account API is running"}


@app.get("/health")
def health(db: Session = Depends(get_db)):
    """Check that the database connection works."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


@app.post("/accounts", response_model=schemas.AccountOut, status_code=201)
def create_account(payload: schemas.AccountCreate, db: Session = Depends(get_db)):
    """Add a new MLBB account to the database."""
    account = models.Account(**payload.model_dump())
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
):
    """Change an account's status to Available, Reserved, or Sold."""
    account = db.get(models.Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    account.status = payload.status
    db.commit()
    db.refresh(account)
    return account
