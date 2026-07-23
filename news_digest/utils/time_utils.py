"""Time utilities for the news digest system."""

from datetime import datetime, timedelta, timezone
from typing import Optional

# China Standard Time
CST = timezone(timedelta(hours=8))


def now_cst() -> datetime:
    """Current time in CST."""
    return datetime.now(CST)


def today_str() -> str:
    """Today's date as YYYY-MM-DD in CST."""
    return now_cst().strftime("%Y-%m-%d")


def now_str() -> str:
    """Current datetime string."""
    return now_cst().strftime("%Y-%m-%d %H:%M")


def is_too_old(time_str: str, max_age_days: int = 3) -> bool:
    """Check if a date string is older than max_age_days."""
    if not time_str:
        return False
    for fmt in ["%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S"]:
        try:
            dt = datetime.strptime(time_str[: len(fmt)], fmt)
            dt = dt.replace(tzinfo=CST)
            age = now_cst() - dt
            return age.days > max_age_days
        except ValueError:
            continue
    return False


def parse_flexible_time(time_str: str) -> Optional[str]:
    """Parse various time formats into YYYY-MM-DD HH:MM."""
    if not time_str:
        return ""
    for fmt in ["%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"]:
        try:
            s = time_str[: len(fmt)]
            dt = datetime.strptime(s, fmt)
            dt = dt.replace(tzinfo=CST)
            return dt.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            continue
    return time_str[:16]
