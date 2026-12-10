from datetime import date, datetime, timezone

from app.clock import today_local


def test_2330_utc_is_next_day_in_zurich_winter():
    assert today_local(datetime(2026, 12, 10, 23, 30, tzinfo=timezone.utc)) == date(2026, 12, 11)


def test_2230_utc_is_same_day_in_zurich_winter():
    assert today_local(datetime(2026, 12, 10, 22, 30, tzinfo=timezone.utc)) == date(2026, 12, 10)


def test_dst_switch():
    assert today_local(datetime(2027, 3, 28, 0, 30, tzinfo=timezone.utc)) == date(2027, 3, 28)


def test_summer_2230_utc_is_next_day():
    assert today_local(datetime(2027, 7, 1, 22, 30, tzinfo=timezone.utc)) == date(2027, 7, 2)
