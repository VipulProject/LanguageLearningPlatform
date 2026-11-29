"""Map per-question scores to stars. The model never assigns the stars."""

from __future__ import annotations

from app.constants import PASS_STAR_RATING, SKILLS


def stars_from_percent(score: float) -> int:
    if score >= 85:
        return 5
    if score >= 70:
        return 4
    if score >= 55:
        return 3
    if score >= 40:
        return 2
    return 1


def map_ratings(scored: list[tuple[str, float]]) -> dict:
    if not scored:
        raise ValueError("scores")
    buckets = {skill: [] for skill in SKILLS}
    for skill, score in scored:
        buckets[skill].append(score)
    skill_stars = {}
    for skill, values in buckets.items():
        average = sum(values) / len(values) if values else 0
        skill_stars[skill] = stars_from_percent(average) if values else 1
    overall_average = sum(score for _, score in scored) / len(scored)
    overall = stars_from_percent(overall_average)
    return {
        "overall": overall,
        "reading": skill_stars["Reading"],
        "writing": skill_stars["Writing"],
        "speaking": skill_stars["Speaking"],
        "passed": overall >= PASS_STAR_RATING,
    }


def result_summary(ratings: dict, next_level: str | None) -> str:
    text = (
        f"{ratings['overall']} stars overall. "
        f"Reading {ratings['reading']}, writing {ratings['writing']}, speaking {ratings['speaking']}."
    )
    if ratings["passed"] and next_level:
        return text + f" This pass opens {next_level}."
    if ratings["passed"]:
        return text + " This is the highest level in the language."
    return text + " A score under 3 stars keeps the next level locked. A retake is not open in this release."
