import calendar
import datetime

from django.conf import settings
from django.utils import timezone
from django.utils.formats import get_format

import datetime

def make_aware(dt, tz=None):
    """Съвместим с Django/zoneinfo: прави naive datetime timezone-aware."""
    if timezone.is_aware(dt):
        return dt
    if tz is None:
        tz = timezone.get_current_timezone()
    # zoneinfo няма .localize()
    return dt.replace(tzinfo=tz)

def date_to_datetime(date):
    """
    If passed a date object (not datetime), returns equivalent timezone-aware datetime at 00:00.
    If passed a naive datetime, localizes it.
    If passed an aware datetime, returns as is.
    """
    tz = timezone.get_current_timezone()

    if isinstance(date, datetime.datetime):

        if timezone.is_aware(date):
            return date
        return tz.localize(date)
    elif isinstance(date, datetime.date):
        dt = datetime.datetime(date.year, date.month, date.day)
        return tz.localize(dt)
    else:
        raise ValueError("Input must be a date or datetime object")


def start_of_day(dt):
    """convert datetime to start of day in local timezone"""
    tz = timezone.get_current_timezone()
    return dt.astimezone(tz).replace(hour=0, minute=0, second=0, microsecond=0)


def end_of_day(dt):
    """convert datetime to end of day in local timezone"""
    tz = timezone.get_current_timezone()
    return dt.astimezone(tz).replace(hour=23, minute=59, second=59, microsecond=999999)


def month_start_and_end(year, month, tz=None):
    import datetime
    import calendar
    from django.utils import timezone

    if tz is None:
        tz = timezone.get_current_timezone()
    start = datetime.datetime(year, month, 1, 0, 0, 0, 0)
    last_day = calendar.monthrange(year, month)[1]
    end = datetime.datetime(year, month, last_day, 23, 59, 59, 999999)
    start = start.replace(tzinfo=tz)
    end = end.replace(tzinfo=tz)
    return start, end


def last_month_dates(dt=None, tz=None):
    from zoneinfo import ZoneInfo
    dt = dt or timezone.now()
    if tz is None:
        tz = ZoneInfo("Europe/Sofia")
    month, year = (12, dt.year - 1) if dt.month == 1 else (dt.month - 1, dt.year)
    start, end = month_start_and_end(year, month, tz=tz)

    return start, end


def format_datetime(dt, fmt=settings.DATETIME_INPUT_FORMATS[0]):
    """Take a date time and return as string formatted date time after converting to localtime"""

    if not dt:
        return ""

    if isinstance(dt, timezone.datetime) and timezone.is_aware(dt):
        dt = timezone.localtime(dt)

    return dt.strftime(fmt)


def format_as_date(dt, fmt=settings.DATE_INPUT_FORMATS[0]):
    """Take a date time and return as string formatted date after converting to localtime"""
    return format_datetime(dt, fmt=fmt)


def format_as_time(dt, fmt=settings.TIME_INPUT_FORMATS[0]):
    return format_datetime(dt, fmt=fmt)


def format_timedelta(td):
    return "" if td is None else str(td)


def parse_datetime(dt_str):
    """Take string and return datetime object"""
    for fmt in get_format("DATETIME_INPUT_FORMATS"):
        try:
            return timezone.datetime.strptime(dt_str, fmt)
        except (ValueError, TypeError):
            continue


def round_to_next_minute(dt):
    """Round a datetime up to the nearest minute"""
    return dt.replace(second=0) + timezone.timedelta(minutes=1)


def parse_date(dt_str, as_date=True):
    """Take a string and return date object"""
    for fmt in get_format("DATE_INPUT_FORMATS"):
        try:
            dt = timezone.datetime.strptime(dt_str, fmt)
            if as_date:
                dt = dt.date()
            return dt
        except (ValueError, TypeError):
            continue
