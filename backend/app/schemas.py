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


# Data the API SENDS BACK about an account.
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
