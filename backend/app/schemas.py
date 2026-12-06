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


# ---------- Phase 11.2: per-seller Telegram settings ----------

# What we SEND BACK about the seller's Telegram setup. The real bot token is a
# secret, so we never return it — only whether one is set and its last 4 chars.
class TelegramSettingsOut(BaseModel):
    channel_id: Optional[str] = None
    seller_chat_id: Optional[str] = None
    contact_username: Optional[str] = None   # seller's own @handle shown to buyers
    bot_token_set: bool = False
    bot_token_hint: Optional[str] = None   # e.g. "…sLhk"


# Data the seller SENDS to save their Telegram setup. Every field is optional:
# a field that is omitted is left unchanged; sending "" clears it.
class TelegramSettingsUpdate(BaseModel):
    bot_token: Optional[str] = None
    channel_id: Optional[str] = None
    seller_chat_id: Optional[str] = None
    contact_username: Optional[str] = None


# Result of the "Test connection" button.
class TelegramTestResult(BaseModel):
    ok: bool
    bot: Optional[str] = None
    channel: Optional[str] = None
    detail: Optional[str] = None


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
    highest_rank: Optional[str] = None
    collector_level: Optional[str] = None
    collection_points: Optional[int] = None
    skin_count: Optional[int] = 0
    total_skins: Optional[int] = None
    price: Optional[Decimal] = None
    currency: str = "MMK"
    status: Literal["Available", "Reserved", "Sold"] = "Available"
    is_draft: Optional[bool] = False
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
    highest_rank: Optional[str] = None
    collector_level: Optional[str] = None
    collection_points: Optional[int] = None
    skin_count: Optional[int] = None
    total_skins: Optional[int] = None
    price: Optional[Decimal] = None
    notes: Optional[str] = None
    status: Optional[Literal["Available", "Reserved", "Sold"]] = None
    is_draft: Optional[bool] = None


# What the OCR endpoint SENDS BACK: its best guesses from a screenshot.
class OCRResult(BaseModel):
    level: Optional[int] = None
    rank: Optional[str] = None
    highest_rank: Optional[str] = None
    collector_level: Optional[str] = None
    collection_points: Optional[int] = None
    skin_count: Optional[int] = None
    total_skins: Optional[int] = None
    raw_text: str = ""
    lines: list[str] = []


# ---------- Phase 6: Account skins ----------

# Data to SAVE a skin onto an account (the seller approved it).
class SkinConfirm(BaseModel):
    skin_name: str
    hero_name: Optional[str] = None
    rarity: Optional[str] = None


# A list of skins to save at once (after reading a screenshot).
class BulkSkins(BaseModel):
    skins: list[SkinConfirm] = []


# ---------- Phase 6: Account recall effects ----------

# One recall effect read from / saved to an account (with its sample image).
class RecallItem(BaseModel):
    effect_name: str
    tier: Optional[str] = None
    image_url: Optional[str] = None


# A list of recall effects to save at once.
class BulkRecall(BaseModel):
    effects: list[RecallItem] = []


# A recall effect stored on an account (sent back to the website).
class RecallOut(BaseModel):
    id: int
    account_id: int
    effect_name: str
    tier: Optional[str] = None
    image_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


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


# ---------- Phase 7: AI sales listing ----------

# A sales listing stored for an account (sent back to the website).
class ListingOut(BaseModel):
    id: int
    account_id: int
    language: str
    content: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# What the "generate" endpoint SENDS BACK: freshly written text (not yet saved),
# plus which engine wrote it ("gemini" = real AI, "template" = built-in fallback).
class ListingGenerated(BaseModel):
    content: str
    source: str


# Data the seller SENDS to save/approve a listing (after reviewing/editing it).
class ListingSave(BaseModel):
    content: str
    status: Optional[Literal["draft", "approved", "posted"]] = None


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
    highest_rank: Optional[str] = None
    collector_level: Optional[str] = None
    collection_points: Optional[int] = None
    skin_count: Optional[int] = None
    total_skins: Optional[int] = None
    price: Optional[Decimal] = None
    currency: str
    status: str
    is_draft: bool = False
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True  # lets Pydantic read directly from the database object
