"""The legislature the Congress and Senate pipelines write into.

The parliamentary pipelines store memberships, votes and documents under
Legislature XV. The Cortes were dissolved by Real Decreto 806/2026, de 5 de
octubre (BOE-A-2026-20742, published 2026-10-06); elections were held on
2026-11-29 and the XVI Legislature is constituted on 2026-12-23.

Until the pipelines are moved to XVI, a source that has started to publish
the new legislature must stop the run instead of being written as XV: the
"active members" lists (Congress CSV, Senate alphabetical index) silently
switch to the new chamber, and writing those rows under XV would attach
XVI members to the previous legislature.
"""

from __future__ import annotations

from datetime import date

CURRENT_LEGISLATURE = 15
CURRENT_LEGISLATURE_ROMAN = "XV"
# Real Decreto 806/2026 (BOE-A-2026-20742), in force on publication.
CURRENT_LEGISLATURE_DISSOLVED_ON: date | None = date(2026, 10, 6)


class LegislatureChanged(RuntimeError):
    pass


def assert_current_legislature_dates(dates: list[date | None], *, source: str) -> None:
    """Refuse membership start dates later than the current legislature's dissolution."""
    if CURRENT_LEGISLATURE_DISSOLVED_ON is None:
        return
    later = sorted(d for d in dates if d and d > CURRENT_LEGISLATURE_DISSOLVED_ON)
    if later:
        raise LegislatureChanged(
            f"{source} lists {len(later)} memberships starting after the dissolution of "
            f"Legislature {CURRENT_LEGISLATURE_ROMAN} on {CURRENT_LEGISLATURE_DISSOLVED_ON} "
            f"(first: {later[0]}). The source now publishes the next legislature; "
            "move the parliamentary pipelines to it (common/legislature.py) instead of "
            f"writing these rows under Legislature {CURRENT_LEGISLATURE_ROMAN}."
        )


def assert_current_legislature_number(number: int | str | None, *, source: str) -> None:
    if number is None:
        return
    if int(number) != CURRENT_LEGISLATURE:
        raise LegislatureChanged(
            f"{source} now refers to Legislature {number}, but the parliamentary "
            f"pipelines write Legislature {CURRENT_LEGISLATURE}; move them to the "
            "new legislature (common/legislature.py) before ingesting it."
        )
