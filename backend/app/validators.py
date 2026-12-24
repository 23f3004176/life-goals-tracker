import re
from datetime import date

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def is_valid_email(email: str) -> bool:
    return bool(email and len(email) <= 180 and EMAIL_RE.match(email))


def parse_int(value, default: int | None = None, *, min_val: int | None = None, max_val: int | None = None):
    """Safely parse an integer, raising ValueError with a clean message on invalid input."""
    if value is None or value == "":
        if default is not None:
            return default
        raise ValueError("A numeric value is required.")
    if isinstance(value, bool):
        raise ValueError("Invalid numeric value.")
    try:
        num = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid numeric value.") from exc
    if min_val is not None:
        num = max(min_val, num)
    if max_val is not None:
        num = min(max_val, num)
    return num


def parse_iso_date(value: str | None) -> str | None:
    """Validate YYYY-MM-DD date strings; returns normalized ISO string or None if empty."""
    if value is None:
        return None
    cleaned = str(value).strip()
    if not cleaned:
        return None
    try:
        return date.fromisoformat(cleaned).isoformat()
    except ValueError as exc:
        raise ValueError("Date must be in YYYY-MM-DD format.") from exc


def sanitize_csv_cell(value) -> str:
    """Mitigate CSV / spreadsheet formula injection while preserving plain text."""
    text = "" if value is None else str(value)
    if text and text[0] in CSV_FORMULA_PREFIXES:
        return f"'{text}"
    return text
