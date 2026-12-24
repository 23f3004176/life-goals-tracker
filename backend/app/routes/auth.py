from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt,
    get_jwt_identity,
    decode_token,
)
from ..extensions import db, cache, limiter
from ..models import User, Notification, RevokedToken, utcnow
from ..auth_utils import active_user_required, current_user, log_activity
from ..validators import is_valid_email

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _revoke_jti(jti: str, token_type: str, exp_ts: int | float | None = None):
    if not jti:
        return
    expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc) if exp_ts else None
    if not RevokedToken.query.filter_by(jti=jti).first():
        db.session.add(RevokedToken(jti=jti, token_type=token_type, expires_at=expires_at))
        db.session.commit()
    cache.set(f"revoked_jti_{jti}", True, timeout=3600)


def _issue_tokens(user: User):
    access = create_access_token(
        identity=str(user.id), additional_claims={"role": user.role, "email": user.email}
    )
    refresh = create_refresh_token(identity=str(user.id))
    return access, refresh


@auth_bp.post("/register")
@limiter.limit("20 per minute")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    title = (data.get("title") or "Aspirant").strip()[:120] or "Aspirant"

    if len(name) < 2:
        return jsonify({"error": "Please enter your full name (at least 2 characters)."}), 400
    if not is_valid_email(email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6 or len(password) > 128:
        return jsonify({"error": "Password must be between 6 and 128 characters long."}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    user = User(name=name[:120], email=email, role="user", status="active", title=title)
    user.set_password(password)
    user.last_login_at = utcnow()
    db.session.add(user)
    db.session.flush()
    db.session.add(
        Notification(
            user_id=user.id,
            title="Swagatam — Welcome to Sankalp!",
            message="Begin your journey by creating your first Sankalp goal or adopting a curated blueprint.",
            kind="wisdom",
        )
    )
    db.session.commit()

    log_activity("USER_REGISTERED", f"New aspirant registered: {user.email}", user, "success")
    access, refresh = _issue_tokens(user)
    return jsonify({"accessToken": access, "refreshToken": refresh, "user": user.to_dict()}), 201


@auth_bp.post("/login")
@limiter.limit("30 per minute")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password. Please verify and try again."}), 401
    if user.status != "active":
        return jsonify({"error": "This account is suspended. Please contact the Sabha Admin."}), 403

    user.last_login_at = utcnow()
    db.session.commit()
    log_activity("USER_LOGIN", f"{user.role.title()} signed in.", user, "info")

    access, refresh = _issue_tokens(user)
    return jsonify({"accessToken": access, "refreshToken": refresh, "user": user.to_dict()})


@auth_bp.post("/demo-login")
@limiter.limit("30 per minute")
def demo_login():
    """Convenient one-click demo access for evaluating Aspirant and Admin experiences."""
    if not current_app.config.get("ENABLE_DEMO_LOGIN", True):
        return jsonify({"error": "Demo login is disabled in this environment."}), 403
    data = request.get_json(silent=True) or {}
    role = (data.get("role") or "user").strip().lower()
    email = "admin@sankalp.in" if role == "admin" else "aarav@sankalp.in"
    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": "Demo account not seeded yet."}), 404
    if user.status != "active":
        return jsonify({"error": "This demo account is currently suspended."}), 403
    user.last_login_at = utcnow()
    db.session.commit()
    log_activity("DEMO_LOGIN", f"Entered demo mode as {role}.", user, "info")
    access, refresh = _issue_tokens(user)
    return jsonify({"accessToken": access, "refreshToken": refresh, "user": user.to_dict()})


@auth_bp.post("/logout")
@jwt_required()
def logout():
    claims = get_jwt()
    _revoke_jti(claims.get("jti"), claims.get("type", "access"), claims.get("exp"))
    data = request.get_json(silent=True) or {}
    raw_refresh = (data.get("refreshToken") or "").strip()
    if raw_refresh:
        try:
            ref_claims = decode_token(raw_refresh)
            if ref_claims.get("type") == "refresh":
                _revoke_jti(ref_claims.get("jti"), "refresh", ref_claims.get("exp"))
        except Exception:
            pass
    return jsonify({"message": "Signed out and session token revoked."})


@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    ident = get_jwt_identity()
    try:
        user_id = int(ident)
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid session."}), 401
    user = db.session.get(User, user_id)
    if not user or user.status != "active":
        return jsonify({"error": "Invalid session."}), 401
    access, _ = _issue_tokens(user)
    return jsonify({"accessToken": access})


@auth_bp.get("/me")
@active_user_required
def me():
    user = current_user()
    return jsonify({"user": user.to_dict(include_stats=True)})


@auth_bp.put("/profile")
@active_user_required
def update_profile():
    user = current_user()
    data = request.get_json(silent=True) or {}
    if "name" in data:
        clean_name = (data["name"] or "").strip()
        if len(clean_name) < 2:
            return jsonify({"error": "Name must be at least 2 characters long."}), 400
        user.name = clean_name[:120]
    if "title" in data:
        user.title = (data["title"] or "Aspirant").strip()[:120] or "Aspirant"
    if "motto" in data:
        user.motto = (data["motto"] or "").strip()[:260]
    if "preferredTheme" in data:
        if data["preferredTheme"] not in ("light", "dark"):
            return jsonify({"error": "Preferred theme must be 'light' or 'dark'."}), 400
        user.preferred_theme = data["preferredTheme"]
    if "dailyFocusTime" in data:
        user.daily_focus_time = (data["dailyFocusTime"] or "").strip()[:40]

    db.session.commit()
    log_activity("PROFILE_UPDATED", "Updated personal profile & preferences.", user, "info")
    return jsonify({"user": user.to_dict(include_stats=True)})


@auth_bp.put("/password")
@active_user_required
def change_password():
    user = current_user()
    data = request.get_json(silent=True) or {}
    current_pw = data.get("currentPassword") or ""
    new_pw = data.get("newPassword") or ""
    if not user.check_password(current_pw):
        return jsonify({"error": "Current password is incorrect."}), 400
    if len(new_pw) < 6 or len(new_pw) > 128:
        return jsonify({"error": "New password must be between 6 and 128 characters."}), 400
    user.set_password(new_pw)
    db.session.commit()
    log_activity("PASSWORD_CHANGED", "Account password updated.", user, "warning")
    return jsonify({"message": "Password updated successfully."})
