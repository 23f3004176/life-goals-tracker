"""Lightweight moderation helper for public blueprint titles, descriptions, and room display names."""
import re

_BLOCKED_TERMS = (
    "spam",
    "crypto-giveaway",
    "free-money",
    "telegram-pump",
    "porn",
    "xxx",
    "casino",
    "betting-tip",
    "scam",
)
_URL_SPAM_RE = re.compile(r"(https?://\S+.*){3,}", re.IGNORECASE)


def contains_abuse(text: str) -> str | None:
    """Return a concise human-readable reason if text trips basic safety filters, else None."""
    low = (text or "").strip().lower()
    if not low:
        return None
    for term in _BLOCKED_TERMS:
        if re.search(rf"\b{re.escape(term)}\b", low):
            return f"Contains disallowed term: '{term}'."
    if _URL_SPAM_RE.search(text or ""):
        return "Too many external links in public content."
    return None
