"""Ethical monetization, Razorpay/Stripe checkout & HMAC-verified webhooks."""
import base64
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import timedelta

from flask import Blueprint, current_app, jsonify, request

from ..auth_utils import active_user_required, current_user, log_activity
from ..extensions import db, limiter
from ..models import Subscription, User, utcnow

billing_bp = Blueprint("billing", __name__, url_prefix="/api/billing")

PLAN_CATALOG = [
    {
        "code": "free",
        "name": "Sadhaka (Forever Free)",
        "badge": "Core Life OS",
        "priceINR": 0,
        "priceUSD": 0,
        "interval": "forever",
        "description": "Everything needed to live intentionally — zero ads, zero guilt, zero paywalls on your data.",
        "features": [
            "Unlimited Sankalp goals & milestones",
            "Daily Sadhana rituals & 2-minute busy-day floor",
            "Dhyana focus timer with heritage soundscapes",
            "Swadhyaya journal + client-side E2E encryption",
            "Public creator blueprints & Sangha circles (up to 3)",
            "Full JSON / CSV / Markdown export anytime",
        ],
    },
    {
        "code": "india_monthly",
        "name": "Sankalp Plus (India Monthly)",
        "badge": "UPI & Cards",
        "priceINR": 149,
        "priceUSD": 0,
        "interval": "month",
        "region": "IN",
        "description": "Support independent, ad-free craft while unlocking deeper reflection and heritage customization.",
        "features": [
            "Everything in Sadhaka Forever Free",
            "Extended 90-day Swadhyaya Coach memory",
            "All heritage skins unlocked instantly",
            "Unlimited Sangha circles & Sabha rooms",
            "Annual Sankalp Patra print-book themes",
            "Priority creator blueprint verification",
        ],
    },
    {
        "code": "india_annual",
        "name": "Sankalp Plus (India Annual)",
        "badge": "Best Value · Save 44%",
        "priceINR": 999,
        "priceUSD": 0,
        "interval": "year",
        "region": "IN",
        "description": "Less than ₹84/month. Funds one month of student scholarship access for every annual supporter.",
        "features": [
            "Everything in India Monthly",
            "Save 44% vs monthly billing",
            "Supporter badge on public creator profile",
            "1 sponsored student scholarship seat included",
        ],
    },
    {
        "code": "student_annual",
        "name": "Vidyarthi Scholar (Annual)",
        "badge": "50% Student Rate",
        "priceINR": 499,
        "priceUSD": 0,
        "interval": "year",
        "region": "IN",
        "description": "Built for UPSC, JEE, NEET, CA, and university learners building calm daily discipline.",
        "features": [
            "Full Sankalp Plus entitlements",
            "Exam-ready Dinacharya focus workflows",
            "Printable Annual Sankalp Patra PDF book",
        ],
    },
    {
        "code": "global_monthly",
        "name": "Sankalp Plus (Global Monthly)",
        "badge": "Stripe",
        "priceINR": 0,
        "priceUSD": 7.99,
        "interval": "month",
        "region": "GLOBAL",
        "description": "Calm, mindful productivity powered by timeless Indian philosophy — zero ads worldwide.",
        "features": [
            "Everything in Sadhaka Forever Free",
            "Extended 90-day Swadhyaya Coach memory",
            "All heritage skins & soundscapes",
            "Unlimited Sangha circles & Sabha rooms",
            "Annual Sankalp Patra print-book themes",
        ],
    },
    {
        "code": "global_annual",
        "name": "Sankalp Plus (Global Annual)",
        "badge": "Best Value · Save 49%",
        "priceINR": 0,
        "priceUSD": 49,
        "interval": "year",
        "region": "GLOBAL",
        "description": "Calm annual commitment at $4.08/mo — also helps fund free student access in India.",
        "features": [
            "Everything in Global Monthly",
            "Save 49% vs monthly billing",
            "Supporter badge & 1 sponsored scholarship",
        ],
    },
    {
        "code": "campus",
        "name": "Campus & Workplace Sangha",
        "badge": "B2B / Institutions",
        "priceINR": 0,
        "priceUSD": 0,
        "interval": "custom",
        "region": "ALL",
        "description": "Private organization cohorts, aggregate wellness analytics (zero private journal access), and mentor dashboards.",
        "features": [
            "Dedicated Organization Workspace (/app/gurukul)",
            "Privacy-first aggregate habit & focus analytics",
            "Cohort invite codes & admin onboarding",
            "Invoice billing for universities & teams",
        ],
    },
]

_PLAN_BY_CODE = {p["code"]: p for p in PLAN_CATALOG}


def _provider_flags():
    return {
        "razorpayConfigured": bool(
            current_app.config.get("RAZORPAY_KEY_ID") and current_app.config.get("RAZORPAY_KEY_SECRET")
        ),
        "stripeConfigured": bool(current_app.config.get("STRIPE_SECRET_KEY")),
    }


def _activate_subscription(sub: Subscription, user: User):
    from ..models import CohortEnrollment, CohortProgram

    now = utcnow()
    sub.status = "active"
    sub.activated_at = now
    if (sub.plan_code or "").startswith("cohort:"):
        slug = sub.plan_code.split("cohort:", 1)[1]
        cohort = CohortProgram.query.filter_by(slug=slug).first()
        if cohort:
            sub.expires_at = now + timedelta(days=int(cohort.duration_days or 30))
            if not CohortEnrollment.query.filter_by(cohort_id=cohort.id, user_id=user.id).first():
                db.session.add(CohortEnrollment(cohort_id=cohort.id, user_id=user.id, status="active"))
    else:
        duration = 365 if sub.interval == "year" else 30
        sub.expires_at = now + timedelta(days=duration)
        user.plan_tier = "supporter"
        user.plan_expires_at = sub.expires_at
        if sub.plan_code in ("india_annual", "global_annual"):
            user.is_scholarship_sponsor = True
    db.session.commit()


@billing_bp.get("/plans")
def get_plans():
    flags = _provider_flags()
    sponsors = User.query.filter_by(is_scholarship_sponsor=True).count()
    return jsonify(
        {
            "plans": PLAN_CATALOG,
            "scholarshipsFunded": sponsors,
            "zeroAdsPledge": True,
            **flags,
        }
    )


@billing_bp.get("/status")
@active_user_required
def billing_status():
    user = current_user()
    subs = (
        Subscription.query.filter_by(user_id=user.id)
        .order_by(Subscription.created_at.desc())
        .limit(10)
        .all()
    )
    return jsonify(
        {
            "planTier": user.plan_tier or "free",
            "planExpiresAt": user.plan_expires_at.isoformat() if user.plan_expires_at else None,
            "isScholarshipSponsor": bool(user.is_scholarship_sponsor),
            "entitlements": {
                "allSkins": (user.plan_tier or "free") != "free",
                "deepCoachMemory": (user.plan_tier or "free") != "free",
                "unlimitedCircles": (user.plan_tier or "free") != "free",
                "printBookThemes": (user.plan_tier or "free") != "free",
            },
            "subscriptions": [s.to_dict() for s in subs],
            **_provider_flags(),
        }
    )


@billing_bp.post("/checkout")
@active_user_required
@limiter.limit("10 per minute")
def create_checkout():
    from ..models import CohortProgram

    user = current_user()
    data = request.get_json(silent=True) or {}
    cohort_slug = (data.get("cohortSlug") or "").strip()
    currency_pref = (data.get("currency") or "INR").strip().upper()
    if cohort_slug:
        cohort = CohortProgram.query.filter_by(slug=cohort_slug, is_active=True).first()
        if not cohort:
            return jsonify({"error": "Cohort not found."}), 404
        if (cohort.price_inr or 0) <= 0 and (cohort.price_usd or 0) <= 0:
            return jsonify({"error": "This cohort is free — enroll directly from /gurukul."}), 400
        plan_code = f"cohort:{cohort.slug}"
        is_india = currency_pref != "USD" and (cohort.price_inr or 0) > 0
        plan = {
            "code": plan_code,
            "name": f"Gurukul: {cohort.title}",
            "priceINR": int(cohort.price_inr or 0),
            "priceUSD": int(cohort.price_usd or 0),
            "interval": "cohort",
            "region": "IN" if is_india else "GLOBAL",
        }
    else:
        plan_code = (data.get("planCode") or "").strip().lower()
        plan = _PLAN_BY_CODE.get(plan_code)
        if not plan or plan_code in ("free", "campus"):
            return jsonify({"error": "Please select a valid Supporter plan."}), 400
        is_india = plan.get("region") == "IN"

    if is_india:
        key_id = current_app.config.get("RAZORPAY_KEY_ID")
        key_secret = current_app.config.get("RAZORPAY_KEY_SECRET")
        if not key_id or not key_secret:
            return (
                jsonify(
                    {
                        "configured": False,
                        "mode": "preview",
                        "provider": "razorpay",
                        "message": (
                            "Live Razorpay/UPI checkout is not configured yet on this server. "
                            "All core Sankalp features remain 100% free while merchant keys are pending."
                        ),
                    }
                ),
                503,
            )
        amount_paise = int(round(plan["priceINR"] * 100))
        payload = json.dumps(
            {
                "amount": amount_paise,
                "currency": "INR",
                "receipt": f"skp_{user.id}_{int(time.time())}",
                "notes": {"userId": str(user.id), "planCode": plan_code},
            }
        ).encode("utf-8")
        auth_b64 = base64.b64encode(f"{key_id}:{key_secret}".encode("utf-8")).decode("ascii")
        req = urllib.request.Request(
            "https://api.razorpay.com/v1/orders",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Basic {auth_b64}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                order = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError):
            return jsonify({"error": "Could not reach Razorpay to create checkout order."}), 502

        sub = Subscription(
            user_id=user.id,
            plan_code=plan_code,
            provider="razorpay",
            provider_order_id=order.get("id", ""),
            currency="INR",
            amount_minor=amount_paise,
            interval=plan["interval"],
            status="pending",
        )
        db.session.add(sub)
        db.session.commit()
        return jsonify(
            {
                "configured": True,
                "provider": "razorpay",
                "orderId": order.get("id"),
                "keyId": key_id,
                "amount": amount_paise,
                "currency": "INR",
                "plan": plan,
            }
        )

    stripe_key = current_app.config.get("STRIPE_SECRET_KEY")
    if not stripe_key:
        return (
            jsonify(
                {
                    "configured": False,
                    "mode": "preview",
                    "provider": "stripe",
                    "message": (
                        "Live Stripe checkout is not configured yet on this server. "
                        "All core Sankalp features remain 100% free while merchant keys are pending."
                    ),
                }
            ),
            503,
        )

    amount_cents = int(round(plan["priceUSD"] * 100))
    app_url = current_app.config.get("APP_BASE_URL", "http://localhost:5173")
    price_env = (
        current_app.config.get("STRIPE_PRICE_GLOBAL_ANNUAL")
        if plan_code == "global_annual"
        else current_app.config.get("STRIPE_PRICE_GLOBAL_MONTHLY")
    )
    form = {
        "mode": "subscription" if price_env else "payment",
        "success_url": f"{app_url}/pricing?checkout=success",
        "cancel_url": f"{app_url}/pricing?checkout=cancelled",
        "customer_email": user.email,
        "client_reference_id": str(user.id),
        "metadata[userId]": str(user.id),
        "metadata[planCode]": plan_code,
    }
    if price_env:
        form["line_items[0][price]"] = price_env
        form["line_items[0][quantity]"] = "1"
    else:
        form["line_items[0][price_data][currency]"] = "usd"
        form["line_items[0][price_data][unit_amount]"] = str(amount_cents)
        form["line_items[0][price_data][product_data][name]"] = plan["name"]
        form["line_items[0][quantity]"] = "1"

    req = urllib.request.Request(
        "https://api.stripe.com/v1/checkout/sessions",
        data=urllib.parse.urlencode(form).encode("utf-8"),
        headers={"Authorization": f"Bearer {stripe_key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            session = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return jsonify({"error": "Could not reach Stripe to create checkout session."}), 502

    sub = Subscription(
        user_id=user.id,
        plan_code=plan_code,
        provider="stripe",
        provider_order_id=session.get("id", ""),
        currency="USD",
        amount_minor=amount_cents,
        interval=plan["interval"],
        status="pending",
    )
    db.session.add(sub)
    db.session.commit()
    return jsonify(
        {
            "configured": True,
            "provider": "stripe",
            "sessionId": session.get("id"),
            "checkoutUrl": session.get("url"),
        }
    )


@billing_bp.post("/webhook/razorpay")
def razorpay_webhook():
    secret = current_app.config.get("RAZORPAY_WEBHOOK_SECRET", "")
    if not secret:
        return jsonify({"error": "Razorpay webhook secret not configured."}), 503

    raw_body = request.get_data() or b""
    sig = (request.headers.get("X-Razorpay-Signature") or "").strip()
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    if not sig or not hmac.compare_digest(expected, sig):
        return jsonify({"error": "Invalid webhook signature."}), 401

    try:
        event = json.loads(raw_body.decode("utf-8"))
    except ValueError:
        return jsonify({"error": "Invalid JSON payload."}), 400

    evt_type = event.get("event", "")
    if evt_type in ("payment.captured", "order.paid"):
        entity = (
            event.get("payload", {}).get("payment", {}).get("entity")
            or event.get("payload", {}).get("order", {}).get("entity")
            or {}
        )
        order_id = entity.get("order_id") or entity.get("id") or ""
        payment_id = entity.get("id") or ""
        sub = Subscription.query.filter_by(provider="razorpay", provider_order_id=order_id).first()
        if sub:
            user = db.session.get(User, sub.user_id)
            if user:
                sub.provider_payment_id = payment_id
                _activate_subscription(sub, user)
                log_activity("SUBSCRIPTION_ACTIVATED", f"Razorpay activated {sub.plan_code}", user, "success")
    return jsonify({"received": True})


@billing_bp.post("/webhook/stripe")
def stripe_webhook():
    secret = current_app.config.get("STRIPE_WEBHOOK_SECRET", "")
    if not secret:
        return jsonify({"error": "Stripe webhook secret not configured."}), 503

    raw_body = request.get_data() or b""
    header = (request.headers.get("Stripe-Signature") or "").strip()
    parts = dict(item.split("=", 1) for item in header.split(",") if "=" in item)
    ts = parts.get("t", "").strip()
    v1 = parts.get("v1", "").strip()
    if not ts or not v1:
        return jsonify({"error": "Missing Stripe signature parameters."}), 401
    try:
        ts_int = int(ts)
    except ValueError:
        return jsonify({"error": "Invalid Stripe signature timestamp."}), 401
    if abs(time.time() - ts_int) > 300:
        return jsonify({"error": "Expired Stripe webhook timestamp."}), 401
    signed_payload = f"{ts}.".encode("utf-8") + raw_body
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, v1):
        return jsonify({"error": "Invalid webhook signature."}), 401

    try:
        event = json.loads(raw_body.decode("utf-8"))
    except ValueError:
        return jsonify({"error": "Invalid JSON payload."}), 400

    if event.get("type") == "checkout.session.completed":
        obj = event.get("data", {}).get("object", {})
        session_id = obj.get("id") or ""
        sub = Subscription.query.filter_by(provider="stripe", provider_order_id=session_id).first()
        if sub:
            user = db.session.get(User, sub.user_id)
            if user:
                sub.provider_payment_id = str(obj.get("payment_intent") or obj.get("subscription") or "")
                _activate_subscription(sub, user)
                log_activity("SUBSCRIPTION_ACTIVATED", f"Stripe activated {sub.plan_code}", user, "success")
    return jsonify({"received": True})


@billing_bp.post("/scholarship/apply")
@active_user_required
@limiter.limit("5 per minute")
def apply_scholarship():
    user = current_user()
    data = request.get_json(silent=True) or {}
    reason = (data.get("reason") or "").strip()[:400]
    institution = (data.get("institution") or "").strip()[:160]
    if len(reason) < 10:
        return jsonify({"error": "Please share a brief note (at least 10 characters) on how Sankalp helps you."}), 400
    log_activity(
        "SCHOLARSHIP_APPLIED",
        f"Institution: {institution or 'Independent'} | Note: {reason}",
        user,
        "info",
    )
    return (
        jsonify(
            {
                "message": "Your Vidyarthi scholarship request has been recorded. We review applications weekly with care.",
            }
        ),
        201,
    )
