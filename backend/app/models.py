"""
models.py
---------
This describes the "accounts" table in Python form, so the backend
can read and write account rows. The table itself was already created
by the database in Phase 1 — here we just map to it.
"""

from sqlalchemy import Column, Integer, Text, Numeric, Boolean, TIMESTAMP, func
from .database import Base


class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    username      = Column(Text, unique=True, nullable=False)
    email         = Column(Text, unique=True)
    password_hash = Column(Text, nullable=False)   # scrambled password, never the real one
    role          = Column(Text, nullable=False, default="seller")  # 'seller' or 'admin'
    # Phase 11.2 — each seller connects their OWN Telegram bot + channel, so
    # publishing and the chatbot run under their own bot (not a shared one).
    telegram_bot_token      = Column(Text)   # from @BotFather (secret)
    telegram_channel_id     = Column(Text)   # where listings post: @channel or -100…
    telegram_seller_chat_id = Column(Text)   # seller's own chat id for buyer alerts
    telegram_contact        = Column(Text)   # seller's own @username (buyers contact)
    created_at    = Column(TIMESTAMP(timezone=True), server_default=func.now())


class Account(Base):
    __tablename__ = "accounts"

    id                = Column(Integer, primary_key=True, index=True)
    seller_id         = Column(Integer, nullable=True)
    title             = Column(Text)
    level             = Column(Integer)
    rank              = Column(Text)           # current rank
    highest_rank      = Column(Text)           # highest/peak rank ever reached
    collector_level   = Column(Text)           # e.g. 'Exalted Collector III'
    collection_points = Column(Integer)
    skin_count        = Column(Integer, default=0)   # skins this account OWNS
    total_skins       = Column(Integer)        # total skins released (e.g. 1165)
    price             = Column(Numeric(12, 2))
    currency          = Column(Text, default="MMK")
    status            = Column(Text, default="Available")  # Available / Reserved / Sold
    is_draft          = Column(Boolean, nullable=False, default=False)  # hidden until finished
    notes             = Column(Text)
    created_at        = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at        = Column(TIMESTAMP(timezone=True), server_default=func.now())


class Image(Base):
    __tablename__ = "images"

    id         = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, nullable=False)
    file_path  = Column(Text, nullable=False)   # web path, e.g. /uploads/abc.png
    image_type = Column(Text)                   # e.g. 'profile', 'skins'
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    # Note: the 'embedding' column (for AI image search) exists in the table
    # but we do not use it until Phase 6, so we leave it out here.


class Skin(Base):
    """One confirmed skin that an account owns (Phase 6)."""
    __tablename__ = "skins"

    id         = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, nullable=False)
    hero_name  = Column(Text)
    skin_name  = Column(Text, nullable=False)
    rarity     = Column(Text)                    # e.g. 'Epic', 'Legend', 'Collector'
    verified   = Column(Boolean, nullable=False, default=False)  # seller confirmed it
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())


class AccountRecall(Base):
    """One recall effect that an account owns (Phase 6), with a sample image."""
    __tablename__ = "account_recall"

    id          = Column(Integer, primary_key=True, index=True)
    account_id  = Column(Integer, nullable=False)
    effect_name = Column(Text, nullable=False)
    tier        = Column(Text)                    # e.g. 'Epic'
    image_url   = Column(Text)                    # e.g. /recall-images/fire_crown.png
    created_at  = Column(TIMESTAMP(timezone=True), server_default=func.now())


class Listing(Base):
    """The AI-written sales text for an account (Phase 7). One per account."""
    __tablename__ = "listings"

    id          = Column(Integer, primary_key=True, index=True)
    account_id  = Column(Integer, nullable=False)
    language    = Column(Text, nullable=False, default="my")   # 'my' = Burmese
    content     = Column(Text, nullable=False)
    status      = Column(Text, nullable=False, default="draft")  # draft/approved/posted
    approved_by = Column(Integer)
    created_at  = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at  = Column(TIMESTAMP(timezone=True), server_default=func.now())
