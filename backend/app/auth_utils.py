from datetime import date, datetime, timezone
from functools import wraps
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt, get_jwt_identity
from .extensions import db
from .models import User, ActivityLog

DEFAULT_TIMEZONE = "Asia/Kolkata"


def get_user_tz(user: User | None) -> ZoneInfo:
    name = (getattr(user, "timezone", None) or DEFAULT_TIMEZONE).strip()
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def user_today(user: User | None = None) -> date:
    """Return today's local date in the user's configured IANA timezone."""
    tz = get_user_tz(user)
    return datetime.now(timezone.utc).astimezone(tz).date()


def is_valid_timezone(name: str) -> bool:
    if not name or len(name) > 64:
        return False
    try:
        ZoneInfo(name)
        return True
    except (ZoneInfoNotFoundError, ValueError):
        return False


def _resolve_pat_user() -> User | None:
    import hashlib
    from flask import request
    from .models import ApiToken, utcnow

    auth_hdr = request.headers.get("Authorization", "")
    if not auth_hdr.startswith("Bearer skp_"):
        return None
    raw = auth_hdr[7:].strip()
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    tok = ApiToken.query.filter_by(token_hash=digest).first()
    if not tok:
        return None
    user = db.session.get(User, tok.user_id)
    if not user or user.status != "active":
        return None
    tok.last_used_at = utcnow()
    db.session.commit()
    return user


def current_user() -> User | None:
    pat_user = _resolve_pat_user()
    if pat_user is not None:
        return pat_user
    ident = get_jwt_identity()
    if ident is None:
        return None
    try:
        return db.session.get(User, int(ident))
    except (TypeError, ValueError):
        return None


def _is_token_version_valid(user: User) -> bool:
    claims = get_jwt() or {}
    return int(claims.get("tv", 1)) == int(user.token_version or 1)


def active_user_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        pat_user = _resolve_pat_user()
        if pat_user is not None:
            return fn(*args, **kwargs)
        verify_jwt_in_request()
        user = current_user()
        if not user:
            return jsonify({"error": "Authentication required."}), 401
        if not _is_token_version_valid(user):
            return jsonify({"error": "Session invalidated after security update. Please sign in again."}), 401
        if user.status != "active":
            return jsonify({"error": "Account is suspended. Contact Sabha Admin."}), 403
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        user = current_user()
        if not user:
            return jsonify({"error": "Authentication required."}), 401
        if not _is_token_version_valid(user):
            return jsonify({"error": "Session invalidated after security update. Please sign in again."}), 401
        if user.status != "active":
            return jsonify({"error": "Account is suspended."}), 403
        if not user.is_admin:
            return jsonify({"error": "Admin privileges required."}), 403
        return fn(*args, **kwargs)

    return wrapper


def log_activity(action: str, details: str = "", user: User | None = None, level: str = "info"):
    try:
        entry = ActivityLog(
            user_id=user.id if user else None,
            actor_email=user.email if user else "system",
            action=action,
            details=details,
            level=level,
        )
        db.session.add(entry)
        db.session.commit()
    except Exception:
        db.session.rollback()
