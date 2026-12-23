"""Normalisation of placeholder dates to None

Some sources spell "no date" as an extreme date, usually one of the boundaries
of the `datetime` type of SQL Server (1753-01-01 to 9999-12-31). Once such a
value is handed to the caller, it can't be told apart from a real date anymore.
"""

from datetime import date, datetime
from typing import Any, Mapping, Optional, Union

# Nothing real is expected at or beyond these dates. These are thresholds
# instead of exact values, as the placeholders vary (e.g. 9999-12-31 23:59:59,
# 9999-12-31 00:00:00 or 9999-03-01).
DEFAULT_NULL_DATES = {"min": "1753-01-01", "max": "2900-01-01"}


def _as_date(value: Union[str, date, None]) -> Optional[date]:
    if value is None:
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value.date() if isinstance(value, datetime) else value


class NullDates(object):
    """The range of dates that a source uses as placeholder for "no date"

    :param config: dict with the keys `min` and `max`: a date at or before
        `min`, or at or after `max` is a placeholder. Both are optional.
    """

    def __init__(self, config: Mapping[str, Union[str, date, None]]) -> None:
        self.min = _as_date(config.get("min"))
        self.max = _as_date(config.get("max"))

    def normalize(self, value: Any) -> Any:
        """Return None for a placeholder date, any other value as-is"""
        if not isinstance(value, datetime):
            return value
        # compare the dates only, as a datetime might or might not be
        # timezone-aware, depending on the source
        day = value.date()
        if self.min is not None and day <= self.min:
            return None
        if self.max is not None and day >= self.max:
            return None
        return value
