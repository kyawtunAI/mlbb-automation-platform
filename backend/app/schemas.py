"""
schemas.py
----------
These describe the SHAPE of data going in and out of the API.
Pydantic checks the data automatically, so bad data is rejected early.

Important: status can ONLY be Available, Reserved, or Sold.
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional, Literal
from pydantic import BaseModel


# ---------- Users / Login ----------

# Data to create a new user (sign up).
class UserCreate(BaseModel):
    username: str
    email: Optional[str] = None
    password: str


# Data we send back about a user (never includes the password).
class UserOut(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    role: str

    class Config:
        from_attributes = True


# Data to log in.
class LoginRequest(BaseModel):
    username: str
    password: str


# What the API returns after a successful login.
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# Data the user SENDS to create a new account.
class AccountCreate(BaseModel):
    title: Optional[str] = None
    level: Optional[int] = None
    rank: Optional[str] = None
    collection_points: Optional[int] = None
    skin_count: Optional[int] = 0
    price: Optional[Decimal] = None
    currency: str = "MMK"
    status: Literal["Available", "Reserved", "Sold"] = "Available"
    notes: Optional[str] = None
    seller_id: Optional[int] = None


# Data the user SENDS to change an account's status.
class AccountStatusUpdate(BaseModel):
    status: Literal["Available", "Reserved", "Sold"]


# Data the user SENDS to update an account. Every field is optional,
# so the website can change just the status, OR apply OCR suggestions
# (level, rank, collection points) — whatever it includes gets updated.
class AccountUpdate(BaseModel):
    title: Optional[str] = None
    level: Optional[int] = None
    rank: Optional[str] = None
    collection_points: Optional[int] = None
    skin_count: Optional[int] = None
    price: Optional[Decimal] = None
    notes: Optional[str] = None
    status: Optional[Literal["Available", "Reserved", "Sold"]] = None


# What the OCR endpoint SENDS BACK: its best guesses from a screenshot.
class OCRResult(BaseModel):
    level: Optional[int] = None
    rank: Optional[str] = None
    collection_points: Optional[int] = None
    raw_text: str = ""
    lines: list[str] = []


# ---------- Phase 6: Skin Recognition ----------

# One guess from the skin library (higher score = more similar).
class SkinMatch(BaseModel):
    skin_name: str
    hero_name: Optional[str] = None
    rarity: Optional[str] = None
    score: float  # 0.0 to 1.0 — how close the match is


# What the "detect skins" endpoint SENDS BACK.
class SkinDetectResult(BaseModel):
    image_id: int
    matches: list[SkinMatch] = []


# One known skin in the reference library.
class SkinLibraryItem(BaseModel):
    id: int
    skin_name: str
    hero_name: Optional[str] = None
    rarity: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# Data to SAVE a confirmed skin onto an account (the seller approved it).
class SkinConfirm(BaseModel):
    skin_name: str
    hero_name: Optional[str] = None
    rarity: Optional[str] = None


# A confirmed skin that an account owns (sent back to the website).
class SkinOut(BaseModel):
    id: int
    account_id: int
    skin_name: str
    hero_name: Optional[str] = None
    rarity: Optional[str] = None
    verified: bool
    created_at: datetime

    class Config:
        from_attributes = True


# Data the API SENDS BACK about an account.
class ImageOut(BaseModel):
    id: int
    account_id: int
    file_path: str
    image_type: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class AccountOut(BaseModel):
    id: int
    seller_id: Optional[int] = None
    title: Optional[str] = None
    level: Optional[int] = None
    rank: Optional[str] = None
    collection_points: Optional[int] = None
    skin_count: Optional[int] = None
    price: Optional[Decimal] = None
    currency: str
    status: str
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True  # lets Pydantic read directly from the database object
