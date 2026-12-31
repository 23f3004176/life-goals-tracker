"""Gurukul cohort marketplace & privacy-first B2B Campus/Workplace workspaces."""
import re
import secrets

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import func

from ..auth_utils import active_user_required, current_user, log_activity
from ..extensions import db, limiter
from ..models import (
    CohortEnrollment,
    CohortProgram,
    FocusSession,
    Goal,
    Habit,
    Organization,
    OrganizationMember,
    PURUSHARTHAS,
    User,
)
from ..moderation import contains_abuse
from ..validators import parse_int

gurukul_bp = Blueprint("gurukul", __name__, url_prefix="/api")


def _slugify(title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", (title or "cohort").lower()).strip("-")[:50] or "cohort"
    return f"{base}-{secrets.token_hex(3)}"


def _ensure_starter_cohorts():
    if CohortProgram.query.count() > 0:
        return
    starters = [
        {
            "slug": "brahma-muhurta-21-day",
            "title": "21-Day Brahma Muhurta Reset",
            "description": "Gentle dawn awakening, pranayama, and 45 minutes of uninterrupted deep study before the world wakes.",
            "pillar": "dharma",
            "duration_days": 21,
            "price_inr": 0,
            "price_usd": 0,
            "creator_name": "Sankalp Curated",
            "schedule_note": "Daily 05:30 AM IST",
        },
        {
            "slug": "upsc-deep-focus-sprint",
            "title": "40-Day UPSC & Exam Focus Sangha",
            "description": "Structured daily revision blocks, calm Swadhyaya review, and peer accountability without noisy chat.",
            "pillar": "artha",
            "duration_days": 40,
            "price_inr": 499,
            "price_usd": 9,
            "creator_name": "Acharya Aarav",
            "schedule_note": "Mon–Sat 06:30 AM IST",
        },
        {
            "slug": "mindful-builder-30",
            "title": "30-Day Calm Founder & Maker Cohort",
            "description": "Ship meaningful work with Sattvic energy — single priority per day, evening shutdown ritual, weekly Samiksha.",
            "pillar": "artha",
            "duration_days": 30,
            "price_inr": 999,
            "price_usd": 19,
            "creator_name": "Meera Nair",
            "schedule_note": "Tue & Thu Live Sprints",
        },
        {
            "slug": "evening-swadhyaya-circle",
            "title": "14-Day Evening Stillness & Journaling",
            "description": "Unplug screens 45 minutes before bed, practice gratitude, and close each day with peaceful clarity.",
            "pillar": "moksha",
            "duration_days": 14,
            "price_inr": 0,
            "price_usd": 0,
            "creator_name": "Sankalp Curated",
            "schedule_note": "Daily 09:00 PM IST",
        },
    ]
    for s in starters:
        db.session.add(CohortProgram(**s))
    db.session.commit()


@gurukul_bp.get("/gurukul/cohorts")
def list_cohorts():
    _ensure_starter_cohorts()
    pillar = (request.args.get("pillar") or "").strip().lower()
    search = (request.args.get("search") or "").strip().lower()
    q = CohortProgram.query.filter_by(is_active=True)
    if pillar in PURUSHARTHAS:
        q = q.filter_by(pillar=pillar)
    items = q.order_by(CohortProgram.price_inr.asc(), CohortProgram.created_at.desc()).all()
    if search:
        items = [
            c
            for c in items
            if search in (c.title or "").lower()
            or search in (c.description or "").lower()
            or search in (c.creator_name or "").lower()
        ]
    counts = dict(
        db.session.query(CohortEnrollment.cohort_id, func.count(CohortEnrollment.id))
        .group_by(CohortEnrollment.cohort_id)
        .all()
    )
    enrolled_ids = set()
    try:
        from flask_jwt_extended import verify_jwt_in_request

        verify_jwt_in_request(optional=True)
        u = current_user()
        if u:
            enrolled_ids = {
                e.cohort_id for e in CohortEnrollment.query.filter_by(user_id=u.id).all()
            }
    except Exception:
        pass

    return jsonify(
        {
            "platformFeePct": 15,
            "cohorts": [
                {
                    **c.to_dict(enrolled_count=int(counts.get(c.id, 0))),
                    "enrolled": c.id in enrolled_ids,
                }
                for c in items
            ],
        }
    )


@gurukul_bp.post("/gurukul/cohorts")
@active_user_required
@limiter.limit("10 per minute")
def create_cohort():
    user = current_user()
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()[:180]
    description = (data.get("description") or "").strip()[:800]
    if len(title) < 4:
        return jsonify({"error": "Cohort title must be at least 4 characters."}), 400
    abuse_err = contains_abuse(f"{title} {description}")
    if abuse_err:
        return jsonify({"error": f"Cohort blocked by safety filter: {abuse_err}"}), 400

    pillar = (data.get("pillar") or "dharma").strip().lower()
    if pillar not in PURUSHARTHAS:
        pillar = "dharma"
    try:
        duration_days = parse_int(data.get("durationDays"), 21, min_val=7, max_val=365)
        price_inr = parse_int(data.get("priceINR"), 0, min_val=0, max_val=50000)
        price_usd = parse_int(data.get("priceUSD"), 0, min_val=0, max_val=1000)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    cohort = CohortProgram(
        slug=_slugify(title),
        title=title,
        description=description,
        pillar=pillar,
        duration_days=duration_days,
        price_inr=price_inr,
        price_usd=price_usd,
        creator_id=user.id,
        creator_name=user.name or "Mentor",
        schedule_note=(data.get("scheduleNote") or "Self-paced + Weekly Sabha").strip()[:120],
        is_active=True,
    )
    db.session.add(cohort)
    db.session.commit()
    log_activity("COHORT_CREATED", f"Created Gurukul cohort '{title}'", user, "success")
    return jsonify({"cohort": cohort.to_dict(enrolled_count=0)}), 201


@gurukul_bp.post("/gurukul/cohorts/<string:slug>/enroll")
@active_user_required
@limiter.limit("20 per minute")
def enroll_cohort(slug: str):
    user = current_user()
    cohort = CohortProgram.query.filter_by(slug=slug, is_active=True).first()
    if not cohort:
        return jsonify({"error": "Cohort not found."}), 404

    existing = CohortEnrollment.query.filter_by(cohort_id=cohort.id, user_id=user.id).first()
    if existing:
        return jsonify({"message": "Already enrolled in this cohort.", "enrolled": True})

    if (cohort.price_inr or 0) > 0 or (cohort.price_usd or 0) > 0:
        has_provider = bool(
            (current_app.config.get("RAZORPAY_KEY_ID") and current_app.config.get("RAZORPAY_KEY_SECRET"))
            or current_app.config.get("STRIPE_SECRET_KEY")
        )
        if not has_provider:
            return (
                jsonify(
                    {
                        "configured": False,
                        "mode": "preview",
                        "message": (
                            "Paid cohort checkout is awaiting live Razorpay/Stripe merchant keys. "
                            "Free community cohorts can be joined immediately."
                        ),
                    }
                ),
                503,
            )
        return (
            jsonify(
                {
                    "requiresCheckout": True,
                    "message": "Complete checkout via /api/billing/checkout to confirm enrollment.",
                }
            ),
            402,
        )

    db.session.add(CohortEnrollment(cohort_id=cohort.id, user_id=user.id, status="active"))
    db.session.commit()
    log_activity("COHORT_ENROLLED", f"Enrolled in cohort '{cohort.title}'", user, "success")
    return jsonify({"message": f"Joined '{cohort.title}'!", "enrolled": True}), 201


# ---------------------------------------------------------------------------
# Privacy-First B2B Campus & Workplace Organization Workspaces
# ---------------------------------------------------------------------------


@gurukul_bp.get("/orgs/me")
@active_user_required
def list_my_orgs():
    user = current_user()
    memberships = OrganizationMember.query.filter_by(user_id=user.id).all()
    orgs = []
    for m in memberships:
        org = m.organization
        if not org:
            continue
        member_cnt = OrganizationMember.query.filter_by(org_id=org.id).count()
        orgs.append(
            {
                **org.to_dict(member_count=member_cnt),
                "myRole": m.role,
            }
        )
    return jsonify({"organizations": orgs})


@gurukul_bp.post("/orgs")
@active_user_required
@limiter.limit("5 per minute")
def create_org():
    user = current_user()
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()[:140]
    org_type = (data.get("orgType") or "campus").strip().lower()
    if org_type not in ("campus", "workplace", "community"):
        org_type = "campus"
    if len(name) < 3:
        return jsonify({"error": "Organization name must be at least 3 characters."}), 400
    abuse_err = contains_abuse(name)
    if abuse_err:
        return jsonify({"error": f"Name blocked by safety filter: {abuse_err}"}), 400

    org = Organization(
        name=name,
        org_type=org_type,
        invite_code=f"ORG-{secrets.token_hex(3).upper()}",
        owner_id=user.id,
    )
    db.session.add(org)
    db.session.flush()
    db.session.add(OrganizationMember(org_id=org.id, user_id=user.id, role="owner"))
    db.session.commit()
    log_activity("ORG_CREATED", f"Created organization workspace '{name}'", user, "success")
    return jsonify({"organization": {**org.to_dict(member_count=1), "myRole": "owner"}}), 201


@gurukul_bp.post("/orgs/join")
@active_user_required
@limiter.limit("10 per minute")
def join_org():
    user = current_user()
    data = request.get_json(silent=True) or {}
    code = (data.get("inviteCode") or "").strip().upper()
    if not code:
        return jsonify({"error": "Invite code is required."}), 400
    org = Organization.query.filter_by(invite_code=code).first()
    if not org:
        return jsonify({"error": "No organization matches that invite code."}), 404
    existing = OrganizationMember.query.filter_by(org_id=org.id, user_id=user.id).first()
    if not existing:
        db.session.add(OrganizationMember(org_id=org.id, user_id=user.id, role="member"))
        db.session.commit()
        log_activity("ORG_JOINED", f"Joined organization '{org.name}'", user, "info")
    cnt = OrganizationMember.query.filter_by(org_id=org.id).count()
    return jsonify({"organization": {**org.to_dict(member_count=cnt), "myRole": existing.role if existing else "member"}})


@gurukul_bp.get("/orgs/<int:org_id>/analytics")
@active_user_required
def org_analytics(org_id: int):
    """Strict privacy-first aggregate telemetry: NEVER exposes private journals or goal titles."""
    user = current_user()
    membership = OrganizationMember.query.filter_by(org_id=org_id, user_id=user.id).first()
    if not membership or membership.role not in ("owner", "admin"):
        return jsonify({"error": "Only organization owners or admins can view aggregate analytics."}), 403

    org = db.session.get(Organization, org_id)
    if not org:
        return jsonify({"error": "Organization not found."}), 404

    member_ids = [m.user_id for m in OrganizationMember.query.filter_by(org_id=org_id).all()]
    member_count = len(member_ids)
    total_goals = db.session.query(func.count(Goal.id)).filter(Goal.user_id.in_(member_ids)).scalar() or 0 if member_ids else 0
    completed_goals = (
        db.session.query(func.count(Goal.id))
        .filter(Goal.user_id.in_(member_ids), Goal.status == "completed")
        .scalar()
        or 0
        if member_ids
        else 0
    )
    avg_progress_raw = (
        db.session.query(func.avg(Goal.progress)).filter(Goal.user_id.in_(member_ids)).scalar()
        if member_ids
        else None
    )
    total_habits = db.session.query(func.count(Habit.id)).filter(Habit.user_id.in_(member_ids)).scalar() or 0 if member_ids else 0
    total_focus_min = (
        db.session.query(func.sum(FocusSession.duration_minutes))
        .filter(FocusSession.user_id.in_(member_ids))
        .scalar()
        or 0
        if member_ids
        else 0
    )
    return jsonify(
        {
            "organization": org.to_dict(member_count=member_count),
            "privacyGuarantee": "Aggregate counts only — individual journals, goals, and notes remain strictly private.",
            "metrics": {
                "memberCount": member_count,
                "totalGoals": int(total_goals),
                "completedGoals": int(completed_goals),
                "avgGoalProgress": round(float(avg_progress_raw)) if avg_progress_raw is not None else 0,
                "activeRituals": int(total_habits),
                "totalFocusMinutes": int(total_focus_min),
            },
        }
    )
