from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt, get_jwt_identity
from .extensions import db
from .models import User, ActivityLog


def current_user() -> User | None:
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
