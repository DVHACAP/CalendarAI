from __future__ import annotations


def travel_warnings(enabled: bool) -> list[dict]:
    """Placeholder for travel time between locations.

    Later, a gap of about 20 minutes on the calendar with different locations
    that need at least an hour of travel should show up as a warning and ask
    the user on the same confirmation page. The flag stays off, so the list
    is empty and free slots still execute without a question.
    """
    if not enabled:
        return []
    return []
