import hashlib
import secrets
from datetime import datetime, timedelta, timezone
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
from ..models import User, Notification, RevokedToken, ActionToken, ActivityLog, utcnow
from ..auth_utils import active_user_required, current_user, log_activity
from ..email_service import send_email
from ..validators import is_valid_email

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _create_action_token(user_id: int, purpose: str, ttl_minutes: int = 30) -> str:
    raw = secrets.token_urlsafe(32)
    db.session.add(
        ActionToken(
            user_id=user_id,
            token_hash=_hash_token(raw),
            purpose=purpose,
            expires_at=utcnow() + timedelta(minutes=ttl_minutes),
        )
    )
    db.session.commit()
    return raw


def _revoke_jti(jti: str, token_type: str, exp_ts: int | float | None = None):
    if not jti:
        return
    expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc) if exp_ts else None
    if not RevokedToken.query.filter_by(jti=jti).first():
        db.session.add(RevokedToken(jti=jti, token_type=token_type, expires_at=expires_at))
        db.session.commit()
    cache.set(f"revoked_jti_{jti}", True, timeout=3600)


def _issue_tokens(user: User):
    tv = int(user.token_version or 1)
    access = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role, "email": user.email, "tv": tv},
    )
    refresh = create_refresh_token(identity=str(user.id), additional_claims={"tv": tv})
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

    ref_code_in = (data.get("referralCode") or "").strip().upper()[:16]
    referrer = (
        User.query.filter_by(referral_code=ref_code_in).first()
        if ref_code_in
        else None
    )
    user = User(
        name=name[:120],
        email=email,
        role="user",
        status="active",
        title=title,
        referral_code=secrets.token_hex(4).upper(),
        referred_by_id=referrer.id if referrer else None,
    )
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

    # Best-effort email verification message when Resend is configured
    verify_token = _create_action_token(user.id, "email_verify", ttl_minutes=60 * 24)
    app_url = current_app.config.get("APP_BASE_URL", "")
    verify_link = f"{app_url}/app/settings?verify={verify_token}"
    send_email(
        user.email,
        "Verify your Sankalp email address",
        f"<p>Namaste {user.name},</p><p>Confirm your email address by visiting <a href='{verify_link}'>this link</a>.</p>",
        f"Namaste {user.name},\n\nConfirm your email: {verify_link}",
    )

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

    if user.totp_enabled and user.totp_secret:
        from ..totp import verify_totp

        code = (data.get("totpCode") or "").strip()
        if not code:
            return jsonify(
                {
                    "requiresTotp": True,
                    "message": "Enter the 6-digit code from your authenticator app.",
                }
            )
        if not verify_totp(user.totp_secret, code):
            return jsonify({"error": "Invalid 6-digit authenticator code. Please try again."}), 401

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
    claims = get_jwt() or {}
    try:
        user_id = int(ident)
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid session."}), 401
    user = db.session.get(User, user_id)
    if not user or user.status != "active":
        return jsonify({"error": "Invalid session."}), 401
    if int(claims.get("tv", 1)) != int(user.token_version or 1):
        return jsonify({"error": "Session invalidated. Please sign in again."}), 401
    access, _ = _issue_tokens(user)
    return jsonify({"accessToken": access})


@auth_bp.post("/forgot-password")
@limiter.limit("5 per minute; 15 per hour")
def forgot_password():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    if not is_valid_email(email):
        return jsonify({"error": "Please enter a valid email address."}), 400

    user = User.query.filter_by(email=email).first()
    email_sent = False
    if user and user.status == "active":
        raw_token = _create_action_token(user.id, "password_reset", ttl_minutes=30)
        app_url = current_app.config.get("APP_BASE_URL", "")
        reset_link = f"{app_url}/reset-password?token={raw_token}"
        res = send_email(
            user.email,
            "Reset your Sankalp password",
            f"<p>Namaste {user.name},</p><p>Use this link (valid for 30 minutes) to reset your password:</p><p><a href='{reset_link}'>{reset_link}</a></p>",
            f"Namaste {user.name},\n\nReset your password (valid 30 min): {reset_link}",
        )
        email_sent = bool(res.get("sent"))
        log_activity("PASSWORD_RESET_REQUESTED", f"Reset requested (email_sent={email_sent}).", user, "warning")

    # Generic message avoids leaking whether the email exists
    payload = {
        "message": "If an active account matches that email, a password reset link has been sent.",
        "emailConfigured": bool(current_app.config.get("RESEND_API_KEY") and current_app.config.get("EMAIL_FROM")),
    }
    return jsonify(payload)


@auth_bp.post("/reset-password")
@limiter.limit("10 per minute")
def reset_password():
    data = request.get_json(silent=True) or {}
    raw_token = (data.get("token") or "").strip()
    new_pw = data.get("newPassword") or ""
    if not raw_token:
        return jsonify({"error": "Reset token is required."}), 400
    if len(new_pw) < 6 or len(new_pw) > 128:
        return jsonify({"error": "New password must be between 6 and 128 characters."}), 400

    rec = ActionToken.query.filter_by(
        token_hash=_hash_token(raw_token), purpose="password_reset"
    ).first()
    now = utcnow()
    expires = rec.expires_at.replace(tzinfo=timezone.utc) if rec and rec.expires_at and rec.expires_at.tzinfo is None else (rec.expires_at if rec else None)
    if not rec or rec.used_at is not None or not expires or expires < now:
        return jsonify({"error": "This reset link is invalid or has expired."}), 400

    user = db.session.get(User, rec.user_id)
    if not user or user.status != "active":
        return jsonify({"error": "Account unavailable."}), 400

    user.set_password(new_pw)
    user.token_version = int(user.token_version or 1) + 1
    rec.used_at = now
    db.session.commit()
    log_activity("PASSWORD_RESET_COMPLETED", "Password reset via single-use token.", user, "warning")
    return jsonify({"message": "Password reset successfully. Please sign in with your new password."})


@auth_bp.post("/verify-email/request")
@active_user_required
@limiter.limit("5 per minute")
def request_email_verification():
    user = current_user()
    if user.email_verified:
        return jsonify({"message": "Your email is already verified.", "emailVerified": True})
    raw_token = _create_action_token(user.id, "email_verify", ttl_minutes=60 * 24)
    app_url = current_app.config.get("APP_BASE_URL", "")
    verify_link = f"{app_url}/app/settings?verify={raw_token}"
    res = send_email(
        user.email,
        "Verify your Sankalp email address",
        f"<p>Namaste {user.name},</p><p>Confirm your email address by visiting <a href='{verify_link}'>this link</a>.</p>",
        f"Namaste {user.name},\n\nConfirm your email: {verify_link}",
    )
    return jsonify(
        {
            "message": (
                "Verification email sent. Please check your inbox."
                if res.get("sent")
                else "Email delivery is not configured on this server (RESEND_API_KEY unset)."
            ),
            "sent": bool(res.get("sent")),
        }
    )


@auth_bp.post("/verify-email/confirm")
def confirm_email_verification():
    data = request.get_json(silent=True) or {}
    raw_token = (data.get("token") or "").strip()
    if not raw_token:
        return jsonify({"error": "Verification token is required."}), 400
    rec = ActionToken.query.filter_by(
        token_hash=_hash_token(raw_token), purpose="email_verify"
    ).first()
    now = utcnow()
    expires = rec.expires_at.replace(tzinfo=timezone.utc) if rec and rec.expires_at and rec.expires_at.tzinfo is None else (rec.expires_at if rec else None)
    if not rec or rec.used_at is not None or not expires or expires < now:
        return jsonify({"error": "Verification link is invalid or has expired."}), 400
    user = db.session.get(User, rec.user_id)
    if not user:
        return jsonify({"error": "Account not found."}), 404
    user.email_verified = True
    rec.used_at = now
    db.session.commit()
    log_activity("EMAIL_VERIFIED", f"Verified email address: {user.email}", user, "success")
    return jsonify({"message": "Email verified successfully!", "emailVerified": True})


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
    if "digestEnabled" in data:
        user.digest_enabled = bool(data["digestEnabled"])
    if "preferredLocale" in data:
        loc = (data["preferredLocale"] or "en").strip().lower()
        if loc in ("en", "hi", "hinglish", "mr", "ta", "te", "bn", "kn", "gu"):
            user.preferred_locale = loc
    if "timezone" in data:
        from ..auth_utils import is_valid_timezone
        from ..extensions import cache

        tz_name = (data["timezone"] or "").strip()
        if not is_valid_timezone(tz_name):
            return jsonify({"error": "Invalid IANA timezone (e.g., Asia/Kolkata, UTC)."}), 400
        user.timezone = tz_name
        cache.delete(f"analytics_user_{user.id}")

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
    # Invalidate all existing sessions across other devices and reissue fresh tokens here
    user.token_version = int(user.token_version or 1) + 1
    db.session.commit()
    log_activity("PASSWORD_CHANGED", "Account password updated; prior sessions invalidated.", user, "warning")
    access, refresh = _issue_tokens(user)
    return jsonify(
        {
            "message": "Password updated successfully. Other active sessions were signed out.",
            "accessToken": access,
            "refreshToken": refresh,
        }
    )


@auth_bp.delete("/me")
@active_user_required
def delete_my_account():
    user = current_user()
    data = request.get_json(silent=True) or {}
    password = data.get("password") or ""
    if not user.check_password(password):
        return jsonify({"error": "Please confirm your current password to delete your account."}), 400
    if user.is_admin:
        other_admins = User.query.filter(User.role == "admin", User.id != user.id).count()
        if other_admins == 0:
            return jsonify({"error": "Cannot delete the last admin account."}), 400

    email = user.email
    uid = user.id
    claims = get_jwt()
    _revoke_jti(claims.get("jti"), claims.get("type", "access"), claims.get("exp"))
    ActivityLog.query.filter_by(user_id=uid).update({"user_id": None})
    db.session.delete(user)
    db.session.commit()
    cache.delete(f"analytics_user_{uid}")
    cache.delete("admin_overview_stats")
    log_activity("USER_SELF_DELETED", f"User deleted their own account: {email}", None, "warning")
    return jsonify({"message": "Your account and personal data have been permanently deleted."})


@auth_bp.get("/providers")
def auth_providers():
    return jsonify(
        {
            "demoEnabled": bool(current_app.config.get("ENABLE_DEMO_LOGIN")),
            "googleEnabled": bool(current_app.config.get("GOOGLE_CLIENT_ID")),
            "googleClientId": current_app.config.get("GOOGLE_CLIENT_ID") or None,
            "magicLinkEmailEnabled": bool(
                current_app.config.get("RESEND_API_KEY") and current_app.config.get("EMAIL_FROM")
            ),
            "pushEnabled": bool(
                current_app.config.get("VAPID_PUBLIC_KEY") and current_app.config.get("VAPID_PRIVATE_KEY")
            ),
        }
    )


@auth_bp.post("/magic-link/request")
@limiter.limit("5 per minute; 15 per hour")
def request_magic_link():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    if not is_valid_email(email):
        return jsonify({"error": "Please enter a valid email address."}), 400

    user = User.query.filter_by(email=email).first()
    sent = False
    if user and user.status == "active":
        raw_token = _create_action_token(user.id, "magic_login", ttl_minutes=20)
        app_url = current_app.config.get("APP_BASE_URL", "")
        magic_url = f"{app_url}/login?magic={raw_token}"
        res = send_email(
            user.email,
            "Your Sankalp sign-in link",
            f"<p>Namaste {user.name},</p><p>Tap to sign in (valid 20 minutes, single use):</p><p><a href='{magic_url}'>{magic_url}</a></p>",
            f"Namaste {user.name},\n\nSign in to Sankalp (valid 20 min): {magic_url}",
        )
        sent = bool(res.get("sent"))
        log_activity("MAGIC_LINK_REQUESTED", f"Magic sign-in requested (email_sent={sent}).", user, "info")

    return jsonify(
        {
            "message": "If an active account matches that email, a one-time sign-in link is on the way.",
            "sent": sent,
            "emailConfigured": bool(current_app.config.get("RESEND_API_KEY") and current_app.config.get("EMAIL_FROM")),
        }
    )


@auth_bp.post("/magic-link/confirm")
@limiter.limit("10 per minute")
def confirm_magic_link():
    data = request.get_json(silent=True) or {}
    raw_token = (data.get("token") or "").strip()
    if not raw_token:
        return jsonify({"error": "Magic link token is required."}), 400

    rec = ActionToken.query.filter_by(
        token_hash=_hash_token(raw_token), purpose="magic_login"
    ).first()
    now = utcnow()
    expires = (
        rec.expires_at.replace(tzinfo=timezone.utc)
        if rec and rec.expires_at and rec.expires_at.tzinfo is None
        else (rec.expires_at if rec else None)
    )
    if not rec or rec.used_at is not None or not expires or expires < now:
        return jsonify({"error": "This sign-in link is invalid or has expired."}), 400

    user = db.session.get(User, rec.user_id)
    if not user or user.status != "active":
        return jsonify({"error": "Account unavailable."}), 400

    rec.used_at = now
    user.email_verified = True
    user.last_login_at = now
    db.session.commit()
    access, refresh = _issue_tokens(user)
    log_activity("MAGIC_LINK_LOGIN", "Signed in via one-time magic link.", user, "success")
    return jsonify({"user": user.to_dict(include_stats=True), "accessToken": access, "refreshToken": refresh})


@auth_bp.get("/export-all")
@active_user_required
def export_full_account():
    """GDPR-ready full personal archive (profile, goals, habits+logs, journals, focus sessions, challenges)."""
    from ..models import ChallengeParticipant, FocusSession, Goal, Habit, JournalEntry

    user = current_user()
    goals = Goal.query.filter_by(user_id=user.id).order_by(Goal.id.asc()).all()
    habits = Habit.query.filter_by(user_id=user.id).order_by(Habit.id.asc()).all()
    journals = JournalEntry.query.filter_by(user_id=user.id).order_by(JournalEntry.entry_date.desc()).all()
    focus = FocusSession.query.filter_by(user_id=user.id).order_by(FocusSession.completed_at.desc()).all()
    cps = ChallengeParticipant.query.filter_by(user_id=user.id).all()

    resp = jsonify(
        {
            "exportedAt": utcnow().isoformat(),
            "format": "sankalp-full-archive-v1",
            "profile": user.to_dict(include_stats=True),
            "goals": [g.to_dict() for g in goals],
            "habits": [h.to_dict() for h in habits],
            "journalEntries": [j.to_dict() for j in journals],
            "focusSessions": [f.to_dict() for f in focus],
            "challenges": [
                {
                    "challengeId": cp.challenge_id,
                    "habitId": cp.habit_id,
                    "startDate": cp.start_date,
                }
                for cp in cps
            ],
        }
    )
    resp.headers["Content-Disposition"] = 'attachment; filename="sankalp_full_archive.json"'
    resp.headers["Cache-Control"] = "no-store"
    return resp


@auth_bp.post("/google")
@limiter.limit("15 per minute")
def google_sign_in():
    """Verify a Google Identity Services ID token (requires GOOGLE_CLIENT_ID)."""
    import json
    import secrets
    import urllib.error
    import urllib.parse
    import urllib.request

    client_id = current_app.config.get("GOOGLE_CLIENT_ID", "").strip()
    if not client_id:
        return jsonify({"error": "Google Sign-In is not configured on this server."}), 503

    data = request.get_json(silent=True) or {}
    id_token = (data.get("credential") or data.get("idToken") or "").strip()
    if not id_token:
        return jsonify({"error": "Google credential token is required."}), 400

    url = f"https://oauth2.googleapis.com/tokeninfo?{urllib.parse.urlencode({'id_token': id_token})}"
    try:
        with urllib.request.urlopen(url, timeout=6) as resp:
            info = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return jsonify({"error": "Could not verify Google sign-in token."}), 401

    if info.get("aud") != client_id or info.get("email_verified") not in ("true", True):
        return jsonify({"error": "Google token audience or email verification failed."}), 401

    email = (info.get("email") or "").strip().lower()
    if not email:
        return jsonify({"error": "Google account email is unavailable."}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        display_name = (info.get("name") or email.split("@")[0]).strip()[:120]
        user = User(
            name=display_name,
            email=email,
            role="user",
            status="active",
            email_verified=True,
        )
        user.set_password(secrets.token_urlsafe(32))
        db.session.add(user)
        db.session.flush()
        log_activity("USER_REGISTERED_GOOGLE", "Created account via Google Sign-In.", user, "success")
    elif user.status != "active":
        return jsonify({"error": "Account is suspended."}), 403
    else:
        user.email_verified = True

    user.last_login_at = utcnow()
    db.session.commit()
    access, refresh = _issue_tokens(user)
    return jsonify({"user": user.to_dict(include_stats=True), "accessToken": access, "refreshToken": refresh})


@auth_bp.get("/referrals")
@active_user_required
def get_referrals():
    """Return user's referral invite code, signup count, and unlocked cosmetic skins."""
    import secrets

    user = current_user()
    if not user.referral_code:
        user.referral_code = f"SKP-{secrets.token_hex(3).upper()}"
        db.session.commit()

    referred_count = User.query.filter_by(referred_by_id=user.id).count()
    rewards = ["Founding Aspirant"]
    unlocked_skins = ["terracotta", "brass", "monsoon"]
    if referred_count >= 1:
        rewards.append("Mysore Sandalwood")
        unlocked_skins.append("sandalwood")
    if referred_count >= 2:
        rewards.append("Ladakh Slate")
        unlocked_skins.append("ladakh")
    if referred_count >= 3:
        rewards.append("Hampi Sandstone")
        unlocked_skins.append("hampi")

    return jsonify(
        {
            "referralCode": user.referral_code,
            "referredCount": referred_count,
            "rewards": rewards,
            "unlockedSkins": unlocked_skins,
            "nextThreshold": 3 if referred_count < 3 else None,
        }
    )


@auth_bp.get("/tokens")
@active_user_required
def list_api_tokens():
    """List Personal Access Tokens (metadata only, never hashes)."""
    from ..models import ApiToken

    user = current_user()
    tokens = ApiToken.query.filter_by(user_id=user.id).order_by(ApiToken.created_at.desc()).all()
    return jsonify({"tokens": [t.to_dict() for t in tokens]})


@auth_bp.post("/tokens")
@active_user_required
@limiter.limit("10 per minute")
def create_api_token():
    """Create a Personal Access Token (skp_...) — raw token is returned exactly once."""
    import secrets
    from ..models import ApiToken

    user = current_user()
    data = request.get_json(silent=True) or {}
    label = (data.get("name") or data.get("label") or "").strip()[:100]
    if len(label) < 2:
        return jsonify({"error": "Please give this token a short name (at least 2 characters)."}), 400

    existing_count = ApiToken.query.filter_by(user_id=user.id).count()
    if existing_count >= 10:
        return jsonify({"error": "Maximum of 10 active Personal Access Tokens reached."}), 400

    raw_token = f"skp_{secrets.token_urlsafe(32)}"
    rec = ApiToken(
        user_id=user.id,
        name=label,
        token_prefix=raw_token[:10],
        token_hash=_hash_token(raw_token),
    )
    db.session.add(rec)
    db.session.commit()
    log_activity("API_TOKEN_CREATED", f"Created Personal Access Token '{label}'.", user, "info")
    return jsonify({"token": raw_token, "record": rec.to_dict()}), 201


@auth_bp.delete("/tokens/<int:token_id>")
@active_user_required
def revoke_api_token(token_id: int):
    from ..models import ApiToken

    user = current_user()
    rec = ApiToken.query.filter_by(id=token_id, user_id=user.id).first()
    if not rec:
        return jsonify({"error": "Token not found."}), 404
    label = rec.name
    db.session.delete(rec)
    db.session.commit()
    log_activity("API_TOKEN_REVOKED", f"Revoked Personal Access Token '{label}'.", user, "warning")
    return jsonify({"message": "Token revoked.", "id": token_id})


@auth_bp.post("/2fa/setup")
@active_user_required
@limiter.limit("10 per minute")
def setup_totp():
    """Generate a fresh RFC 6238 TOTP secret (not enforced until verified)."""
    from ..totp import generate_totp_secret, provisioning_uri

    user = current_user()
    if user.totp_enabled:
        return jsonify({"error": "Two-factor authentication is already enabled."}), 400
    secret = generate_totp_secret()
    user.totp_secret = secret
    user.totp_enabled = False
    db.session.commit()
    uri = provisioning_uri(secret, user.email, issuer="Sankalp")
    return jsonify({"secret": secret, "otpauthUri": uri})


@auth_bp.post("/2fa/verify")
@active_user_required
@limiter.limit("15 per minute")
def verify_enable_totp():
    """Verify the first 6-digit authenticator code and activate TOTP 2FA."""
    from ..totp import verify_totp

    user = current_user()
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or data.get("totpCode") or "").strip()
    if not user.totp_secret:
        return jsonify({"error": "Run 2FA setup first before verifying."}), 400
    if not verify_totp(user.totp_secret, code):
        return jsonify({"error": "Invalid 6-digit authenticator code."}), 400
    user.totp_enabled = True
    db.session.commit()
    log_activity("TOTP_ENABLED", "Enabled RFC 6238 two-factor authentication.", user, "success")
    return jsonify({"totpEnabled": True, "message": "Two-factor authentication enabled."})


@auth_bp.post("/2fa/disable")
@active_user_required
@limiter.limit("10 per minute")
def disable_totp():
    """Disable TOTP 2FA after verifying either current password or a valid 6-digit code."""
    from ..totp import verify_totp

    user = current_user()
    data = request.get_json(silent=True) or {}
    password = data.get("password") or ""
    code = (data.get("code") or data.get("totpCode") or "").strip()
    pw_ok = bool(password and user.check_password(password))
    code_ok = bool(user.totp_secret and code and verify_totp(user.totp_secret, code))
    if not pw_ok and not code_ok:
        return jsonify({"error": "Provide your current password or a valid 6-digit code to disable 2FA."}), 400
    user.totp_enabled = False
    user.totp_secret = None
    db.session.commit()
    log_activity("TOTP_DISABLED", "Disabled two-factor authentication.", user, "warning")
    return jsonify({"totpEnabled": False, "message": "Two-factor authentication disabled."})

