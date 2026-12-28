from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func
from ..extensions import db, cache
from ..models import Challenge, ChallengeParticipant, Habit
from ..auth_utils import active_user_required, current_user, log_activity, user_today

challenges_bp = Blueprint("challenges", __name__, url_prefix="/api/challenges")


@challenges_bp.get("")
@jwt_required(optional=True)
def list_challenges():
    user = current_user()
    challenges = Challenge.query.order_by(Challenge.duration_days.asc(), Challenge.id.asc()).all()
    counts = dict(
        db.session.query(ChallengeParticipant.challenge_id, func.count(ChallengeParticipant.id))
        .group_by(ChallengeParticipant.challenge_id)
        .all()
    )

    my_map = {}
    today_iso = None
    if user:
        today_iso = user_today(user).isoformat()
        for cp in ChallengeParticipant.query.filter_by(user_id=user.id).all():
            my_map[cp.challenge_id] = cp

    items = []
    for ch in challenges:
        data = ch.to_dict(participants_count=counts.get(ch.id, 0))
        cp = my_map.get(ch.id)
        if cp:
            completed_days = 0
            completed_today = False
            if cp.habit:
                dates = cp.habit.completed_dates()
                completed_days = sum(1 for d in dates if d >= cp.start_date)
                completed_today = today_iso in dates if today_iso else False
            capped = min(completed_days, ch.duration_days)
            pct = min(100, round((capped / max(1, ch.duration_days)) * 100))
            data.update(
                {
                    "joined": True,
                    "habitId": cp.habit_id,
                    "startDate": cp.start_date,
                    "completedDays": capped,
                    "progressPct": pct,
                    "completed": capped >= ch.duration_days,
                    "completedToday": completed_today,
                }
            )
        else:
            data.update(
                {
                    "joined": False,
                    "habitId": None,
                    "startDate": None,
                    "completedDays": 0,
                    "progressPct": 0,
                    "completed": False,
                    "completedToday": False,
                }
            )
        items.append(data)

    return jsonify({"challenges": items})


@challenges_bp.post("/<string:slug>/join")
@active_user_required
def join_challenge(slug: str):
    user = current_user()
    ch = Challenge.query.filter_by(slug=slug).first()
    if not ch:
        return jsonify({"error": "Vrata challenge not found."}), 404

    existing = ChallengeParticipant.query.filter_by(challenge_id=ch.id, user_id=user.id).first()
    if existing:
        return jsonify({"message": "Already participating in this Vrata challenge.", "joined": True, "habitId": existing.habit_id})

    # Reuse an existing identically titled habit if present, otherwise create one cleanly
    habit = Habit.query.filter_by(user_id=user.id, title=ch.daily_ritual_title).first()
    if not habit:
        habit = Habit(
            user_id=user.id,
            title=ch.daily_ritual_title,
            sanskrit_name=ch.devanagari[:120],
            pillar=ch.pillar,
            time_of_day="Morning",
            target_per_week=7,
            grace_days_per_week=1,
        )
        db.session.add(habit)
        db.session.flush()

    cp = ChallengeParticipant(
        challenge_id=ch.id,
        user_id=user.id,
        habit_id=habit.id,
        start_date=user_today(user).isoformat(),
    )
    db.session.add(cp)
    db.session.commit()
    cache.delete(f"analytics_user_{user.id}")
    log_activity("CHALLENGE_JOINED", f"Joined Vrata challenge '{ch.title}'", user, "success")
    return (
        jsonify(
            {
                "message": f"Joined '{ch.title}'! Daily ritual added to Sadhana.",
                "joined": True,
                "habitId": habit.id,
                "startDate": cp.start_date,
            }
        ),
        201,
    )


@challenges_bp.delete("/<string:slug>/leave")
@active_user_required
def leave_challenge(slug: str):
    user = current_user()
    ch = Challenge.query.filter_by(slug=slug).first()
    if not ch:
        return jsonify({"error": "Vrata challenge not found."}), 404

    cp = ChallengeParticipant.query.filter_by(challenge_id=ch.id, user_id=user.id).first()
    if not cp:
        return jsonify({"error": "You are not participating in this challenge."}), 404

    db.session.delete(cp)
    db.session.commit()
    log_activity("CHALLENGE_LEFT", f"Left Vrata challenge '{ch.title}'", user, "info")
    return jsonify({"message": f"Left '{ch.title}'. Your Sadhana habit history remains safe."})
