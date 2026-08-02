"""时间工具测试"""

from datetime import datetime, timedelta

from src.utils.time_utils import (
    format_time_range,
    get_next_scheduled_time,
    get_time_range,
    is_business_hours,
    is_trading_hours,
)


def test_get_time_range():
    start, end = get_time_range(minutes_ago=5)
    assert end - start == timedelta(minutes=5)
    assert start <= datetime.now() <= end


def test_format_time_range():
    start = datetime(2026, 8, 2, 10, 0)
    end = datetime(2026, 8, 2, 10, 5)
    assert format_time_range(start, end) == "10:00-10:05"


def test_is_trading_hours_weekend():
    # 2026-08-02 是周日
    assert not is_trading_hours(datetime(2026, 8, 2, 10, 30))


def test_is_trading_hours_morning_session():
    # 2026-08-03 是周一
    assert is_trading_hours(datetime(2026, 8, 3, 10, 30))
    assert not is_trading_hours(datetime(2026, 8, 3, 12, 0))


def test_is_business_hours():
    assert is_business_hours(datetime(2026, 8, 3, 10, 0))
    assert not is_business_hours(datetime(2026, 8, 3, 20, 0))


def test_get_next_scheduled_time():
    now = datetime(2026, 8, 3, 10, 3)
    next_time = get_next_scheduled_time(interval_minutes=5, now=now)
    assert next_time.minute == 5
    assert next_time.hour == 10
