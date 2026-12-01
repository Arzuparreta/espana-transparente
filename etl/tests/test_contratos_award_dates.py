from datetime import date

from contratacion.contratos import plausible_award_date


def test_two_digit_year_award_dates_are_discarded_not_guessed():
    assert plausible_award_date(date(20, 8, 24), today=date(2026, 12, 1)) is None
    assert plausible_award_date(date(1, 1, 3), today=date(2026, 12, 1)) is None


def test_award_dates_far_in_the_future_are_discarded():
    assert plausible_award_date(date(2029, 6, 14), today=date(2026, 12, 1)) is None
    assert plausible_award_date(date(2026, 12, 20), today=date(2026, 12, 1)) == date(2026, 12, 20)


def test_ordinary_award_dates_are_kept():
    assert plausible_award_date(date(1996, 12, 2), today=date(2026, 12, 1)) == date(1996, 12, 2)
    assert plausible_award_date(None) is None
