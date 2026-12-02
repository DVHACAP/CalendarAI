from __future__ import annotations

from datetime import datetime


def intervals_overlap(start_a: datetime, end_a: datetime, start_b: datetime, end_b: datetime) -> bool:
    """Touching endpoints do not overlap. 15:00-16:00 is free after an event that ends at 15:00."""
    return start_a < end_b and start_b < end_a
