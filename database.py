"""
database.py
Async MongoDB client using Motor.  All collection access goes through here.
"""

from __future__ import annotations

import os
from functools import lru_cache

import motor.motor_asyncio
from dotenv import load_dotenv

load_dotenv()

MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME: str = os.getenv("DB_NAME", "adaptive_engine")


@lru_cache(maxsize=1)
def get_client() -> motor.motor_asyncio.AsyncIOMotorClient:
    return motor.motor_asyncio.AsyncIOMotorClient(MONGO_URI)


def get_db() -> motor.motor_asyncio.AsyncIOMotorDatabase:
    return get_client()[DB_NAME]


def get_questions_collection() -> motor.motor_asyncio.AsyncIOMotorCollection:
    return get_db()["questions"]


def get_sessions_collection() -> motor.motor_asyncio.AsyncIOMotorCollection:
    return get_db()["user_sessions"]


async def ping() -> bool:
    """Return True if MongoDB is reachable."""
    try:
        await get_client().admin.command("ping")
        return True
    except Exception:
        return False
