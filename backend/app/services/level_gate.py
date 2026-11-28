"""Which levels a learner can see.

The current level is the highest course level with a passed assessment.
The next level becomes visible. With no pass yet, only Novice is visible.
"""

from app.constants import LEVELS


def visible_levels(passed_levels: set[str]) -> set[str]:
    highest = -1
    for index, level in enumerate(LEVELS):
        if level in passed_levels:
            highest = index
    last = min(len(LEVELS) - 1, highest + 1)
    return set(LEVELS[: last + 1])


def current_level(passed_levels: set[str]) -> str | None:
    for level in reversed(LEVELS):
        if level in passed_levels:
            return level
    return None
