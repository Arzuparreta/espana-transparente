from datetime import date

import pytest
from common import legislature


def test_memberships_after_the_dissolution_stop_the_run():
    with pytest.raises(legislature.LegislatureChanged, match="next legislature"):
        legislature.assert_current_legislature_dates(
            [date(2023, 8, 17), date(2026, 12, 23)], source="CSV")


def test_xv_memberships_pass():
    legislature.assert_current_legislature_dates([date(2023, 8, 17), date(2025, 3, 1), None], source="CSV")


def test_senate_links_to_another_legislature_stop_the_run():
    legislature.assert_current_legislature_number("15", source="index")
    legislature.assert_current_legislature_number(None, source="index")
    with pytest.raises(legislature.LegislatureChanged):
        legislature.assert_current_legislature_number("16", source="index")
