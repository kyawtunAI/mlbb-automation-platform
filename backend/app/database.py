"""
database.py
-----------
This file opens the connection to our PostgreSQL database.
Every part of the backend uses this to read and write data.
"""

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Load settings from the .env file (like DATABASE_URL).
load_dotenv()

# Where is the database? If .env is missing, use this local default.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://mlbb_admin:mlbb_dev_pass_2026@localhost:5432/mlbb",
)

# The "engine" is the actual connection to PostgreSQL.
# pool_pre_ping=True quietly checks the connection is still alive before using it.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

# A "session" is one conversation with the database (one request = one session).
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class that our table models inherit from.
Base = declarative_base()


def get_db():
    """Give one database session to a request, then close it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
