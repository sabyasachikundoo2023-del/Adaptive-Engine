"""
ai_insights.py
Generates a personalised 3-step study plan via the Anthropic API (Claude)
once a testing session is complete.

Falls back gracefully if the API key is absent or the call fails.
"""

from __future__ import annotations

import os
from collections import defaultdict

import anthropic
from dotenv import load_dotenv

from models import ResponseRecord

load_dotenv()

_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError("ANTHROPIC_API_KEY is not set.")
        _client = anthropic.Anthropic(api_key=api_key)
    return _client


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _summarise_performance(responses: list[ResponseRecord]) -> dict:
    """Return a compact performance summary from session responses."""
    topic_stats: dict[str, dict] = defaultdict(lambda: {"correct": 0, "total": 0})
    max_difficulty = 0.0

    for r in responses:
        topic_stats[r.topic]["total"] += 1
        if r.is_correct:
            topic_stats[r.topic]["correct"] += 1
        if r.difficulty > max_difficulty:
            max_difficulty = r.difficulty

    weak_topics = [
        topic
        for topic, stats in topic_stats.items()
        if stats["total"] > 0 and (stats["correct"] / stats["total"]) < 0.6
    ]

    return {
        "topic_stats": {
            t: {**v, "accuracy": round(v["correct"] / v["total"] * 100, 1)}
            for t, v in topic_stats.items()
        },
        "weak_topics": weak_topics,
        "max_difficulty_reached": round(max_difficulty, 2),
        "total_questions": len(responses),
        "overall_accuracy": round(
            sum(1 for r in responses if r.is_correct) / len(responses) * 100, 1
        )
        if responses
        else 0,
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def generate_study_plan(
    responses: list[ResponseRecord],
    final_theta: float,
) -> str:
    """
    Call the Anthropic API and return a 3-step personalised study plan.
    Returns a fallback string if the API is unavailable.
    """
    if not responses:
        return "No responses recorded – unable to generate a study plan."

    summary = _summarise_performance(responses)

    prompt = f"""You are an expert GRE tutor. A student just completed an adaptive diagnostic test.

Here is their performance summary:
- Total questions answered: {summary['total_questions']}
- Overall accuracy: {summary['overall_accuracy']}%
- Estimated ability score (0–1 scale): {round(final_theta, 3)}
- Maximum difficulty reached: {summary['max_difficulty_reached']}
- Topic breakdown:
{chr(10).join(f"  • {t}: {v['correct']}/{v['total']} correct ({v['accuracy']}%)" for t, v in summary['topic_stats'].items())}
- Weak topics (< 60% accuracy): {', '.join(summary['weak_topics']) or 'None identified'}

Based on this data, generate a concise, actionable **3-Step Personalised Study Plan** for this student.
Each step should:
1. Target a specific weakness or knowledge gap.
2. Recommend concrete resources or practice strategies.
3. Be achievable within 1–2 weeks.

Format your response as:
Step 1: <title>
<2-3 sentence description>

Step 2: <title>
<2-3 sentence description>

Step 3: <title>
<2-3 sentence description>

Keep the tone encouraging and specific."""

    try:
        client = _get_client()
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=600,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text
    except Exception as exc:
        return (
            f"[Study plan unavailable – API error: {exc}]\n\n"
            f"Manual summary: You answered {summary['overall_accuracy']}% correctly. "
            f"Focus on: {', '.join(summary['weak_topics']) or 'all topics for reinforcement'}."
        )
