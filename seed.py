"""
seed.py
Run once to populate MongoDB with 20 diverse GRE-style questions.

Usage:
    python seed.py
"""

from __future__ import annotations

import asyncio
import os

import motor.motor_asyncio
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "adaptive_engine")

QUESTIONS = [
    # ── Algebra (difficulty 0.1 – 0.5) ──────────────────────────────────────
    {
        "text": "If 3x + 7 = 22, what is the value of x?",
        "options": {"A": "3", "B": "5", "C": "6", "D": "7"},
        "correct_answer": "B",
        "difficulty": 0.1,
        "topic": "Algebra",
        "tags": ["linear equations", "arithmetic"],
    },
    {
        "text": "Which of the following is equivalent to 2(x + 3) - 4?",
        "options": {"A": "2x + 2", "B": "2x - 2", "C": "2x + 10", "D": "2x + 6"},
        "correct_answer": "A",
        "difficulty": 0.2,
        "topic": "Algebra",
        "tags": ["expressions", "simplification"],
    },
    {
        "text": "If x² = 49 and x > 0, what is x + 3?",
        "options": {"A": "8", "B": "10", "C": "52", "D": "12"},
        "correct_answer": "B",
        "difficulty": 0.3,
        "topic": "Algebra",
        "tags": ["quadratics", "square roots"],
    },
    {
        "text": "For which value of x is the expression (x² - 9) / (x - 3) undefined?",
        "options": {"A": "0", "B": "3", "C": "-3", "D": "9"},
        "correct_answer": "B",
        "difficulty": 0.45,
        "topic": "Algebra",
        "tags": ["rational expressions", "domain"],
    },
    {
        "text": "If f(x) = 3x² - 2x + 1, what is f(-2)?",
        "options": {"A": "9", "B": "17", "C": "13", "D": "5"},
        "correct_answer": "B",
        "difficulty": 0.55,
        "topic": "Algebra",
        "tags": ["functions", "substitution"],
    },

    # ── Geometry (difficulty 0.3 – 0.75) ─────────────────────────────────────
    {
        "text": "A rectangle has length 8 and width 5. What is its area?",
        "options": {"A": "26", "B": "40", "C": "13", "D": "80"},
        "correct_answer": "B",
        "difficulty": 0.1,
        "topic": "Geometry",
        "tags": ["area", "rectangles"],
    },
    {
        "text": "The radius of a circle is 6. What is its circumference? (Use π ≈ 3.14)",
        "options": {"A": "18.84", "B": "37.68", "C": "113.04", "D": "12"},
        "correct_answer": "B",
        "difficulty": 0.3,
        "topic": "Geometry",
        "tags": ["circle", "circumference"],
    },
    {
        "text": "In a right triangle, the two legs are 5 and 12. What is the hypotenuse?",
        "options": {"A": "13", "B": "17", "C": "7", "D": "11"},
        "correct_answer": "A",
        "difficulty": 0.4,
        "topic": "Geometry",
        "tags": ["Pythagorean theorem", "right triangle"],
    },
    {
        "text": "A cylinder has radius 3 and height 7. What is its volume? (Use π ≈ 3.14)",
        "options": {"A": "197.82", "B": "65.94", "C": "132", "D": "282"},
        "correct_answer": "A",
        "difficulty": 0.6,
        "topic": "Geometry",
        "tags": ["volume", "3D shapes"],
    },
    {
        "text": "Two parallel lines are cut by a transversal. If one co-interior angle is 65°, what is the other?",
        "options": {"A": "65°", "B": "115°", "C": "25°", "D": "90°"},
        "correct_answer": "B",
        "difficulty": 0.7,
        "topic": "Geometry",
        "tags": ["parallel lines", "angles", "transversal"],
    },

    # ── Vocabulary (difficulty 0.2 – 0.9) ────────────────────────────────────
    {
        "text": "Choose the word most similar in meaning to BENEVOLENT.",
        "options": {"A": "Malicious", "B": "Indifferent", "C": "Charitable", "D": "Aloof"},
        "correct_answer": "C",
        "difficulty": 0.2,
        "topic": "Vocabulary",
        "tags": ["synonyms", "GRE word list"],
    },
    {
        "text": "Which word best describes someone who is GARRULOUS?",
        "options": {"A": "Taciturn", "B": "Loquacious", "C": "Reticent", "D": "Laconic"},
        "correct_answer": "B",
        "difficulty": 0.5,
        "topic": "Vocabulary",
        "tags": ["synonyms", "speech"],
    },
    {
        "text": "ENERVATE most nearly means:",
        "options": {"A": "Energize", "B": "Weaken", "C": "Annoy", "D": "Enlighten"},
        "correct_answer": "B",
        "difficulty": 0.65,
        "topic": "Vocabulary",
        "tags": ["GRE word list", "synonyms"],
    },
    {
        "text": "Select the word most opposite to TRUCULENT.",
        "options": {"A": "Belligerent", "B": "Amicable", "C": "Contentious", "D": "Hostile"},
        "correct_answer": "B",
        "difficulty": 0.75,
        "topic": "Vocabulary",
        "tags": ["antonyms", "GRE word list"],
    },
    {
        "text": "PROPITIOUS most nearly means:",
        "options": {"A": "Ominous", "B": "Neutral", "C": "Favorable", "D": "Controversial"},
        "correct_answer": "C",
        "difficulty": 0.85,
        "topic": "Vocabulary",
        "tags": ["GRE word list", "synonyms", "advanced"],
    },

    # ── Data Analysis / Statistics (difficulty 0.35 – 0.9) ───────────────────
    {
        "text": "The mean of 4, 8, 12, and x is 10. What is x?",
        "options": {"A": "14", "B": "16", "C": "10", "D": "12"},
        "correct_answer": "B",
        "difficulty": 0.35,
        "topic": "Data Analysis",
        "tags": ["mean", "averages"],
    },
    {
        "text": "In a dataset {2, 4, 4, 4, 5, 5, 7, 9}, what is the mode?",
        "options": {"A": "5", "B": "4", "C": "4.5", "D": "7"},
        "correct_answer": "B",
        "difficulty": 0.2,
        "topic": "Data Analysis",
        "tags": ["mode", "descriptive statistics"],
    },
    {
        "text": "A bag has 5 red and 3 blue marbles. What is the probability of drawing 2 red marbles without replacement?",
        "options": {"A": "5/14", "B": "25/64", "C": "10/56", "D": "1/2"},
        "correct_answer": "A",
        "difficulty": 0.65,
        "topic": "Data Analysis",
        "tags": ["probability", "combinatorics"],
    },
    {
        "text": "Which measure of central tendency is LEAST affected by extreme outliers?",
        "options": {"A": "Mean", "B": "Mode", "C": "Median", "D": "Range"},
        "correct_answer": "C",
        "difficulty": 0.5,
        "topic": "Data Analysis",
        "tags": ["statistics", "outliers", "central tendency"],
    },

    # ── Critical Reasoning (difficulty 0.7 – 0.95) ───────────────────────────
    {
        "text": (
            "All mammals are warm-blooded. Whales are mammals. "
            "Which conclusion MUST be true?"
        ),
        "options": {
            "A": "Whales live in water",
            "B": "Whales are warm-blooded",
            "C": "All warm-blooded animals are mammals",
            "D": "Some mammals are not warm-blooded",
        },
        "correct_answer": "B",
        "difficulty": 0.7,
        "topic": "Critical Reasoning",
        "tags": ["syllogism", "deductive logic"],
    },
    {
        "text": (
            "A study shows that cities with more ice cream sales have higher drowning rates. "
            "What is the most likely explanation?"
        ),
        "options": {
            "A": "Ice cream causes drowning",
            "B": "Drowning causes ice cream sales to rise",
            "C": "A third variable (hot weather) drives both",
            "D": "The data is fabricated",
        },
        "correct_answer": "C",
        "difficulty": 0.9,
        "topic": "Critical Reasoning",
        "tags": ["correlation vs causation", "confounding variable"],
    },
]


async def seed() -> None:
    client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URI)
    db = client[DB_NAME]
    collection = db["questions"]

    # Avoid duplicate seeding
    existing = await collection.count_documents({})
    if existing >= len(QUESTIONS):
        print(f"[seed] {existing} questions already exist – skipping.")
        return

    await collection.delete_many({})   # clean slate
    result = await collection.insert_many(QUESTIONS)
    print(f"[seed] Inserted {len(result.inserted_ids)} questions successfully.")
    client.close()


if __name__ == "__main__":
    asyncio.run(seed())
