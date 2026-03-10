"""
main.py
FastAPI application – Adaptive Diagnostic Engine.

Endpoints
---------
GET  /health                         - DB connectivity check
POST /session/start                  - Create a new test session
GET  /next-question?session_id=...   - Fetch best-fit next question
POST /submit-answer                  - Submit answer, update IRT score
GET  /session/{session_id}           - Inspect full session state
"""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from bson import ObjectId

import database
import algorithm
import ai_insights
from models import (
    NextQuestionResponse,
    QuestionResponse,
    ResponseRecord,
    StartSessionResponse,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
    UserSessionBase,
)

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Adaptive Diagnostic Engine",
    description="GRE-style 1D adaptive testing powered by IRT + Claude AI",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_QUESTIONS = 10


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/health", tags=["System"])
async def health_check():
    db_ok = await database.ping()
    return {"status": "ok" if db_ok else "degraded", "db_connected": db_ok}


# ---------------------------------------------------------------------------
# Session management
# ---------------------------------------------------------------------------

@app.post("/session/start", response_model=StartSessionResponse, tags=["Session"])
async def start_session():
    """Create a new UserSession with baseline ability θ = 0.5."""
    sessions = database.get_sessions_collection()
    session_id = str(uuid.uuid4())
    doc = {
        "session_id": session_id,
        "current_ability_theta": 0.5,
        "responses": [],
        "is_completed": False,
        "created_at": datetime.utcnow(),
        "study_plan": None,
    }
    await sessions.insert_one(doc)
    return StartSessionResponse(
        session_id=session_id,
        message="Session started. Call GET /next-question?session_id=<id> to begin.",
    )


@app.get("/session/{session_id}", tags=["Session"])
async def get_session(session_id: str):
    """Return full session state (for debugging / results page)."""
    sessions = database.get_sessions_collection()
    doc = await sessions.find_one({"session_id": session_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Session not found.")
    doc["_id"] = str(doc["_id"])
    return doc


# ---------------------------------------------------------------------------
# Core adaptive loop
# ---------------------------------------------------------------------------

@app.get("/next-question", response_model=NextQuestionResponse, tags=["Adaptive Engine"])
async def next_question(session_id: str = Query(..., description="Active session ID")):
    """
    Return the question whose difficulty is closest to the student's current
    ability estimate (maximum information selection under the 1PL IRT model).
    """
    sessions = database.get_sessions_collection()
    session = await sessions.find_one({"session_id": session_id})

    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session["is_completed"]:
        raise HTTPException(status_code=400, detail="Session already completed.")

    answered_ids = [r["question_id"] for r in session.get("responses", [])]
    theta = session["current_ability_theta"]

    question_doc = await algorithm.get_next_question(theta, answered_ids)

    if not question_doc:
        raise HTTPException(status_code=404, detail="No more questions available.")

    question = QuestionResponse(
        id=question_doc["_id"],
        text=question_doc["text"],
        options=question_doc["options"],
        correct_answer="",       # never sent to client
        difficulty=question_doc["difficulty"],
        topic=question_doc["topic"],
        tags=question_doc.get("tags", []),
    )

    return NextQuestionResponse(
        session_id=session_id,
        question_number=len(answered_ids) + 1,
        question=question,
        current_ability_theta=round(theta, 4),
    )


@app.post("/submit-answer", response_model=SubmitAnswerResponse, tags=["Adaptive Engine"])
async def submit_answer(payload: SubmitAnswerRequest):
    """
    1. Verify the answer against MongoDB.
    2. Update IRT ability score using the 1PL online update rule.
    3. Persist response to the session.
    4. If 10 questions answered → mark completed and generate AI study plan.
    """
    sessions = database.get_sessions_collection()
    questions = database.get_questions_collection()

    # ── Fetch session ────────────────────────────────────────────────────────
    session = await sessions.find_one({"session_id": payload.session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if session["is_completed"]:
        raise HTTPException(status_code=400, detail="Session already completed.")

    # ── Fetch question (with correct_answer) ─────────────────────────────────
    if not ObjectId.is_valid(payload.question_id):
        raise HTTPException(status_code=400, detail="Invalid question_id format.")

    question = await questions.find_one({"_id": ObjectId(payload.question_id)})
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")

    # ── Evaluate answer ───────────────────────────────────────────────────────
    is_correct = payload.selected_answer.upper() == question["correct_answer"].upper()
    theta = session["current_ability_theta"]
    new_theta = algorithm.update_ability(theta, question["difficulty"], is_correct)

    # ── Build response record ─────────────────────────────────────────────────
    record = ResponseRecord(
        question_id=payload.question_id,
        selected_answer=payload.selected_answer.upper(),
        is_correct=is_correct,
        difficulty=question["difficulty"],
        topic=question["topic"],
    )

    # ── Persist update ────────────────────────────────────────────────────────
    current_responses = session.get("responses", [])
    current_responses.append(record.model_dump())
    questions_answered = len(current_responses)
    is_completed = questions_answered >= MAX_QUESTIONS

    update_fields: dict = {
        "current_ability_theta": new_theta,
        "responses": current_responses,
        "is_completed": is_completed,
    }

    study_plan: str | None = None

    if is_completed:
        # Reconstruct ResponseRecord objects for the AI module
        response_records = [ResponseRecord(**r) for r in current_responses]
        study_plan = await ai_insights.generate_study_plan(response_records, new_theta)
        update_fields["study_plan"] = study_plan

    await sessions.update_one(
        {"session_id": payload.session_id},
        {"$set": update_fields},
    )

    return SubmitAnswerResponse(
        is_correct=is_correct,
        correct_answer=question["correct_answer"],
        updated_ability_theta=new_theta,
        questions_answered=questions_answered,
        is_completed=is_completed,
        study_plan=study_plan,
    )
