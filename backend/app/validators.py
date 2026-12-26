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


def unescape_csv_cell(value) -> str:
    """Reverse sanitize_csv_cell() only when a leading apostrophe guards a formula prefix."""
    text = "" if value is None else str(value)
    if len(text) >= 2 and text[0] == "'" and text[1] in CSV_FORMULA_PREFIXES:
        return text[1:]
    return text


def parse_pagination(args, default_per_page: int = 20, max_per_page: int = 100) -> tuple[bool, int, int]:
    """Return (requested, page, per_page) from Flask request.args.

    Backward-compatible: when neither page nor per_page is provided, requested is False.
    """
    raw_page = args.get("page")
    raw_per = args.get("per_page") or args.get("perPage")
    requested = raw_page is not None or raw_per is not None
    page = parse_int(raw_page, 1, min_val=1)
    per_page = parse_int(raw_per, default_per_page, min_val=1, max_val=max_per_page)
    return requested, page, per_page


def paginate_list(items: list, args, default_per_page: int = 20, max_per_page: int = 100) -> tuple[list, dict]:
    """Slice a list according to ?page=&per_page= and return (slice, pagination_meta)."""
    import math

    requested, page, per_page = parse_pagination(args, default_per_page, max_per_page)
    total = len(items)
    if not requested:
        return items, {
            "page": 1,
            "perPage": max(total, 1),
            "total": total,
            "totalPages": 1,
            "hasNext": False,
            "hasPrev": False,
        }
    total_pages = max(1, math.ceil(total / per_page))
    safe_page = min(page, total_pages)
    start = (safe_page - 1) * per_page
    end = start + per_page
    return items[start:end], {
        "page": safe_page,
        "perPage": per_page,
        "total": total,
        "totalPages": total_pages,
        "hasNext": safe_page < total_pages,
        "hasPrev": safe_page > 1,
    }
