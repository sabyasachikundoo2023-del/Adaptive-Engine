"""
algorithm.py
1-Parameter Logistic (1PL) Item Response Theory engine.

Model
-----
The probability that a student with ability θ answers a question with
difficulty b correctly is:

    P(correct | θ, b) = 1 / (1 + exp(-D * (θ - b)))

where D = 1.702 (scaling constant that maps the logistic to the normal ogive).

Ability update (EAP-style gradient step)
-----------------------------------------
After each response we nudge θ toward the ML estimate using a fixed learning
rate (lr).  This is a lightweight online update that keeps computation O(1)
per step without full Bayesian quadrature:

    If correct:   θ_new = θ + lr * (1 - P(correct | θ, b))
    If incorrect: θ_new = θ - lr * P(correct | θ, b)

θ is clipped to [0.05, 0.95] so it stays in a valid difficulty range.

Next-question selection
-----------------------
The engine fetches all un-answered questions from MongoDB and returns the one
whose difficulty is closest to the student's current θ (maximum information
point under the 1PL model).
"""

from __future__ import annotations

import math
from typing import Any

from bson import ObjectId

from database import get_questions_collection

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

D: float = 1.702          # logistic-to-normal scaling constant
LR: float = 0.15          # learning rate for ability update
THETA_MIN: float = 0.05
THETA_MAX: float = 0.95


# ---------------------------------------------------------------------------
# Core IRT functions
# ---------------------------------------------------------------------------

def irt_probability(theta: float, difficulty: float) -> float:
    """P(correct | θ=theta, b=difficulty) under the 1PL model."""
    return 1.0 / (1.0 + math.exp(-D * (theta - difficulty)))


def update_ability(theta: float, difficulty: float, is_correct: bool) -> float:
    """
    Online EAP gradient step.
    Returns new theta clipped to [THETA_MIN, THETA_MAX].
    """
    p = irt_probability(theta, difficulty)
    if is_correct:
        new_theta = theta + LR * (1.0 - p)
    else:
        new_theta = theta - LR * p
    return round(max(THETA_MIN, min(THETA_MAX, new_theta)), 4)


# ---------------------------------------------------------------------------
# Next-question selector
# ---------------------------------------------------------------------------

async def get_next_question(
    current_theta: float,
    answered_ids: list[str],
) -> dict[str, Any] | None:
    """
    Query MongoDB for all un-answered questions and return the one whose
    difficulty is closest to current_theta (max-information selection).

    Returns the raw MongoDB document or None if no questions remain.
    """
    collection = get_questions_collection()

    # Build exclusion filter
    exclude_oids = [ObjectId(qid) for qid in answered_ids if ObjectId.is_valid(qid)]

    cursor = collection.find(
        {"_id": {"$nin": exclude_oids}},
        {"correct_answer": 0},   # never expose answer to the API layer
    )
    questions: list[dict[str, Any]] = await cursor.to_list(length=None)

    if not questions:
        return None

    # Select question with difficulty nearest to current ability
    best = min(questions, key=lambda q: abs(q["difficulty"] - current_theta))
    best["_id"] = str(best["_id"])
    return best
