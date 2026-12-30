import hmac
import json
import re
import secrets
import urllib.error
import urllib.request
from datetime import datetime, timezone
from flask import Blueprint, Response, current_app, jsonify, request
from ..extensions import db, cache, limiter
from ..models import Goal, Habit, HabitLog, JournalEntry, User
from ..auth_utils import active_user_required, current_user, log_activity, user_today

integrations_bp = Blueprint("integrations", __name__, url_prefix="/api")


def _ics_escape(value: str) -> str:
    return (
        (value or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def _parse_focus_hour_minute(raw: str) -> tuple[int, int]:
    """Parse strings like '05:30 AM (Brahma Muhurta)' or '18:00' into (hour24, minute)."""
    m = re.search(r"(\d{1,2}):(\d{2})\s*(AM|PM)?", raw or "", re.IGNORECASE)
    if not m:
        return 5, 30
    hour = int(m.group(1))
    minute = int(m.group(2))
    ampm = (m.group(3) or "").upper()
    if ampm == "PM" and hour < 12:
        hour += 12
    elif ampm == "AM" and hour == 12:
        hour = 0
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return 5, 30
    return hour, minute


@integrations_bp.get("/calendar/sankalp.ics")
@active_user_required
def export_calendar_ics():
    user = current_user()
    now_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    today = user_today(user)
    hour, minute = _parse_focus_hour_minute(user.daily_focus_time)
    start_str = f"{today.strftime('%Y%m%d')}T{hour:02d}{minute:02d}00"

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Sankalp//Life Goals & Daily Sadhana//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Sankalp — Daily Focus & Goals",
        "BEGIN:VEVENT",
        f"UID:sankalp-focus-{user.id}@sankalp.app",
        f"DTSTAMP:{now_stamp}",
        f"DTSTART:{start_str}",
        "DURATION:PT45M",
        "RRULE:FREQ=DAILY",
        f"SUMMARY:{_ics_escape('Sankalp Daily Focus & Sadhana')}",
        f"DESCRIPTION:{_ics_escape(user.motto or 'Protected daily window for deep focus and daily rituals.')}",
        "END:VEVENT",
    ]

    goals = Goal.query.filter_by(user_id=user.id).filter(Goal.status != "completed").all()
    for g in goals:
        if not g.target_date:
            continue
        compact = g.target_date.replace("-", "")
        if not re.fullmatch(r"\d{8}", compact):
            continue
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:sankalp-goal-{g.id}@sankalp.app",
                f"DTSTAMP:{now_stamp}",
                f"DTSTART;VALUE=DATE:{compact}",
                f"SUMMARY:{_ics_escape(f'Sankalp Target: {g.title}')}",
                f"DESCRIPTION:{_ics_escape(g.intention or g.description or f'Pillar: {g.pillar.title()}')}",
                "END:VEVENT",
            ]
        )

    ics_body = _build_ics_for_user(user)
    return Response(
        ics_body,
        mimetype="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="sankalp.ics"'},
    )


def _build_ics_for_user(user: User) -> str:
    now_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    today = user_today(user)
    hour, minute = _parse_focus_hour_minute(user.daily_focus_time)
    start_str = f"{today.strftime('%Y%m%d')}T{hour:02d}{minute:02d}00"

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Sankalp//Life Goals & Daily Sadhana//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Sankalp — Daily Focus & Goals",
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
        "BEGIN:VEVENT",
        f"UID:sankalp-focus-{user.id}@sankalp.app",
        f"DTSTAMP:{now_stamp}",
        f"DTSTART:{start_str}",
        "DURATION:PT45M",
        "RRULE:FREQ=DAILY",
        f"SUMMARY:{_ics_escape('Sankalp Daily Focus & Sadhana')}",
        f"DESCRIPTION:{_ics_escape(user.motto or 'Protected daily window for deep focus and daily rituals.')}",
        "END:VEVENT",
    ]

    goals = Goal.query.filter_by(user_id=user.id).filter(Goal.status != "completed").all()
    for g in goals:
        if not g.target_date:
            continue
        compact = g.target_date.replace("-", "")
        if not re.fullmatch(r"\d{8}", compact):
            continue
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:sankalp-goal-{g.id}@sankalp.app",
                f"DTSTAMP:{now_stamp}",
                f"DTSTART;VALUE=DATE:{compact}",
                f"SUMMARY:{_ics_escape(f'Sankalp Target: {g.title}')}",
                f"DESCRIPTION:{_ics_escape(g.intention or g.description or f'Pillar: {g.pillar.title()}')}",
                "END:VEVENT",
            ]
        )

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


@integrations_bp.get("/calendar/feed-info")
@active_user_required
def get_webcal_feed_info():
    user = current_user()
    if not user.webcal_token:
        user.webcal_token = secrets.token_urlsafe(24)
        db.session.commit()
    return jsonify({"token": user.webcal_token, "path": f"/api/calendar/feed/{user.webcal_token}.ics"})


@integrations_bp.post("/calendar/feed/rotate")
@active_user_required
def rotate_webcal_feed():
    user = current_user()
    user.webcal_token = secrets.token_urlsafe(24)
    db.session.commit()
    return jsonify({"token": user.webcal_token, "path": f"/api/calendar/feed/{user.webcal_token}.ics"})


@integrations_bp.get("/calendar/feed/<string:feed_token>.ics")
def public_webcal_feed(feed_token: str):
    """Live read-only subscribable WebCal feed (Google/Apple/Outlook auto-sync)."""
    tok = (feed_token or "").strip()
    if len(tok) < 16:
        return jsonify({"error": "Invalid calendar feed token."}), 404
    user = User.query.filter_by(webcal_token=tok, status="active").first()
    if not user:
        return jsonify({"error": "Calendar feed not found or rotated."}), 404
    return Response(
        _build_ics_for_user(user),
        mimetype="text/calendar; charset=utf-8",
        headers={"Cache-Control": "public, max-age=300"},
    )


def _send_telegram_reply(chat_id: str, text: str):
    token = current_app.config.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token or not chat_id:
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5):
            pass
    except (urllib.error.URLError, TimeoutError):
        pass


@integrations_bp.get("/integrations/telegram/status")
@active_user_required
def telegram_status():
    user = current_user()
    return jsonify(
        {
            "configured": bool(current_app.config.get("TELEGRAM_BOT_TOKEN")),
            "linked": bool(user.telegram_chat_id),
            "linkCode": user.telegram_link_code,
        }
    )


@integrations_bp.post("/integrations/telegram/link-code")
@active_user_required
@limiter.limit("10 per minute")
def generate_telegram_link_code():
    user = current_user()
    code = f"SK-{secrets.token_hex(3).upper()}"
    user.telegram_link_code = code
    db.session.commit()
    return jsonify({"linkCode": code, "command": f"/start {code}"})


@integrations_bp.post("/integrations/telegram/unlink")
@active_user_required
def unlink_telegram():
    user = current_user()
    user.telegram_chat_id = None
    user.telegram_link_code = None
    db.session.commit()
    return jsonify({"linked": False, "message": "Telegram disconnected."})


@integrations_bp.post("/integrations/telegram/webhook")
@limiter.limit("60 per minute")
def telegram_webhook():
    expected_secret = current_app.config.get("TELEGRAM_WEBHOOK_SECRET", "").strip()
    if not expected_secret:
        return jsonify({"error": "Telegram webhook is not configured on this server."}), 503

    provided = (request.headers.get("X-Telegram-Bot-Api-Secret-Token") or "").strip()
    if not provided or not hmac.compare_digest(provided, expected_secret):
        return jsonify({"error": "Unauthorized webhook request."}), 401

    update = request.get_json(silent=True) or {}
    message = update.get("message") or update.get("edited_message") or {}
    chat = message.get("chat") or {}
    chat_id = str(chat.get("id", "")).strip()
    text = (message.get("text") or "").strip()
    if not chat_id or not text:
        return jsonify({"ok": True, "reply": ""})

    # /start <CODE> links account
    if text.lower().startswith("/start "):
        code = text.split(None, 1)[1].strip().upper()
        user = User.query.filter_by(telegram_link_code=code).first()
        if not user:
            reply = "That link code was not found or already used. Generate a fresh code in Sankalp Settings."
            _send_telegram_reply(chat_id, reply)
            return jsonify({"ok": True, "reply": reply})
        # Ensure chat_id isn't attached to another user
        conflict = User.query.filter(User.telegram_chat_id == chat_id, User.id != user.id).first()
        if conflict:
            conflict.telegram_chat_id = None
        user.telegram_chat_id = chat_id
        user.telegram_link_code = None
        db.session.commit()
        reply = (
            f"Namaste {user.name}! Your Telegram is now linked to Sankalp.\n"
            "Try:\n• /today — view today's rituals\n• done <habit> — check off a habit\n• win: <note> — log a quick win"
        )
        _send_telegram_reply(chat_id, reply)
        log_activity("TELEGRAM_LINKED", "Connected Telegram quick-log bot", user, "success")
        return jsonify({"ok": True, "reply": reply})

    user = User.query.filter_by(telegram_chat_id=chat_id).first()
    if not user:
        reply = "Your chat is not linked yet. Open Sankalp Settings → Telegram Quick-Log to generate a /start code."
        _send_telegram_reply(chat_id, reply)
        return jsonify({"ok": True, "reply": reply})

    today_iso = user_today(user).isoformat()
    lower = text.lower()

    if lower.startswith("/today") or lower == "today":
        habits = Habit.query.filter_by(user_id=user.id).order_by(Habit.id.asc()).all()
        if not habits:
            reply = "You have no Sadhana habits yet. Create one in Sankalp to track daily!"
        else:
            rows = []
            done_n = 0
            for h in habits:
                done = today_iso in h.completed_dates()
                if done:
                    done_n += 1
                rows.append(f"{'✅' if done else '⬜'} {h.title}")
            reply = f"Today's Sadhana ({done_n}/{len(habits)}):\n" + "\n".join(rows)
        _send_telegram_reply(chat_id, reply)
        return jsonify({"ok": True, "reply": reply})

    if lower.startswith("done "):
        query = text[5:].strip().lower()
        habits = Habit.query.filter_by(user_id=user.id).all()
        match = next((h for h in habits if query in h.title.lower() or query in (h.sanskrit_name or "").lower()), None)
        if not match:
            reply = f"Could not find a habit matching '{text[5:].strip()}'. Send /today to list them."
        else:
            log = HabitLog.query.filter_by(habit_id=match.id, log_date=today_iso).first()
            if not log:
                db.session.add(HabitLog(habit_id=match.id, log_date=today_iso, completed=True))
            else:
                log.completed = True
            db.session.commit()
            cache.delete(f"analytics_user_{user.id}")
            reply = f"✅ Logged '{match.title}' for {today_iso}. Keep your flame steady!"
        _send_telegram_reply(chat_id, reply)
        return jsonify({"ok": True, "reply": reply})

    if lower.startswith("win:"):
        note = text[4:].strip()
        if not note:
            reply = "Write your win after 'win:', e.g. 'win: Finished morning run'."
        else:
            entry = JournalEntry.query.filter_by(user_id=user.id, entry_date=today_iso).first()
            if entry:
                entry.wins = f"{entry.wins}\n{note}".strip() if entry.wins else note
            else:
                db.session.add(
                    JournalEntry(
                        user_id=user.id,
                        entry_date=today_iso,
                        title="Quick Win (Telegram)",
                        mood="grateful",
                        wins=note,
                    )
                )
            db.session.commit()
            cache.delete(f"analytics_user_{user.id}")
            reply = "Saved to today's Swadhyaya wins! Well done."
        _send_telegram_reply(chat_id, reply)
        return jsonify({"ok": True, "reply": reply})

    reply = "Commands: /today | done <habit> | win: <note>"
    _send_telegram_reply(chat_id, reply)
    return jsonify({"ok": True, "reply": reply})


@integrations_bp.get("/integrations/push/status")
@active_user_required
def push_status():
    from ..models import PushSubscription

    user = current_user()
    vapid_pub = current_app.config.get("VAPID_PUBLIC_KEY", "").strip()
    vapid_priv = current_app.config.get("VAPID_PRIVATE_KEY", "").strip()
    count = PushSubscription.query.filter_by(user_id=user.id).count()
    return jsonify(
        {
            "configured": bool(vapid_pub and vapid_priv),
            "vapidPublicKey": vapid_pub or None,
            "subscribed": count > 0,
            "subscriptionCount": count,
        }
    )


@integrations_bp.post("/integrations/push/subscribe")
@active_user_required
def push_subscribe():
    import ipaddress
    from urllib.parse import urlparse
    from ..models import PushSubscription

    user = current_user()
    data = request.get_json(silent=True) or {}
    endpoint = (data.get("endpoint") or "").strip()[:500]
    keys = data.get("keys") or {}
    parsed = urlparse(endpoint)
    host = (parsed.hostname or "").lower()
    is_local_dev = host == "localhost" and parsed.scheme == "http"
    if not host or (not is_local_dev and parsed.scheme != "https"):
        return jsonify({"error": "A valid HTTPS push endpoint is required."}), 400
    if not is_local_dev:
        try:
            ip_obj = ipaddress.ip_address(host)
            if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
                return jsonify({"error": "Private or loopback push endpoints are not allowed."}), 400
        except ValueError:
            if host in ("localhost", "metadata.google.internal") or host.endswith(".local"):
                return jsonify({"error": "Invalid push endpoint host."}), 400

    existing = PushSubscription.query.filter_by(endpoint=endpoint).first()
    if existing:
        if existing.user_id != user.id:
            return jsonify({"error": "This push subscription is already registered to another account."}), 409
        existing.p256dh = str(keys.get("p256dh") or "")[:256]
        existing.auth = str(keys.get("auth") or "")[:128]
        existing.user_agent = (request.headers.get("User-Agent") or "")[:200]
    else:
        db.session.add(
            PushSubscription(
                user_id=user.id,
                endpoint=endpoint,
                p256dh=str(keys.get("p256dh") or "")[:256],
                auth=str(keys.get("auth") or "")[:128],
                user_agent=(request.headers.get("User-Agent") or "")[:200],
            )
        )
    db.session.commit()
    return jsonify({"subscribed": True, "message": "Smart browser reminders enabled!"}), 201


@integrations_bp.post("/integrations/push/unsubscribe")
@active_user_required
def push_unsubscribe():
    from ..models import PushSubscription

    user = current_user()
    data = request.get_json(silent=True) or {}
    endpoint = (data.get("endpoint") or "").strip()
    if endpoint:
        PushSubscription.query.filter_by(user_id=user.id, endpoint=endpoint).delete()
    else:
        PushSubscription.query.filter_by(user_id=user.id).delete()
    db.session.commit()
    return jsonify({"subscribed": False, "message": "Browser reminders turned off."})

