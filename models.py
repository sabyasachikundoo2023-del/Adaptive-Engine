"""
models.py
Pydantic schemas for Questions, UserSession, and API request/response bodies.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from enum import Enum

from pydantic import BaseModel, Field
from bson import ObjectId


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class PyObjectId(str):
    """Coerce MongoDB ObjectId ↔ str so Pydantic is happy."""

    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v: Any) -> str:
        if not ObjectId.is_valid(v):
            raise ValueError(f"Invalid ObjectId: {v}")
        return str(v)


# ---------------------------------------------------------------------------
# Question
# ---------------------------------------------------------------------------

class QuestionBase(BaseModel):
    text: str
    options: dict[str, str]          # e.g. {"A": "...", "B": "...", "C": "...", "D": "..."}
    correct_answer: str              # "A" | "B" | "C" | "D"
    difficulty: float = Field(..., ge=0.1, le=1.0)
    topic: str                       # e.g. "Algebra", "Vocabulary"
    tags: list[str] = []


class QuestionInDB(QuestionBase):
    id: PyObjectId = Field(alias="_id")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True


class QuestionResponse(QuestionBase):
    """Returned to the client – no correct_answer leak."""
    id: str

    class Config:
        populate_by_name = True


# ---------------------------------------------------------------------------
# UserSession
# ---------------------------------------------------------------------------

class ResponseRecord(BaseModel):
    question_id: str
    selected_answer: str
    is_correct: bool
    difficulty: float
    topic: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class UserSessionBase(BaseModel):
    session_id: str
    current_ability_theta: float = 0.5   # IRT ability score ∈ (0, 1)
    responses: list[ResponseRecord] = []
    is_completed: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    study_plan: str | None = None


class UserSessionInDB(UserSessionBase):
    id: PyObjectId = Field(alias="_id")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True


# ---------------------------------------------------------------------------
# API request / response bodies
# ---------------------------------------------------------------------------

class StartSessionResponse(BaseModel):
    session_id: str
    message: str


class NextQuestionResponse(BaseModel):
    session_id: str
    question_number: int             # 1-based
    question: QuestionResponse
    current_ability_theta: float


class SubmitAnswerRequest(BaseModel):
    session_id: str
    question_id: str
    selected_answer: str


class SubmitAnswerResponse(BaseModel):
    is_correct: bool
    correct_answer: str
    updated_ability_theta: float
    questions_answered: int
    is_completed: bool
    study_plan: str | None = None    # populated only when test ends
