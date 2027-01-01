"""Dynamic programmatic SEO sitemap & crawler meta resolver."""
from xml.sax.saxutils import escape

from flask import Blueprint, Response, current_app, jsonify, request

from ..models import Goal, GoalTemplate

seo_bp = Blueprint("seo", __name__, url_prefix="/api/seo")

INDIAN_CITIES = (
    "Delhi",
    "Mumbai",
    "Bengaluru",
    "Hyderabad",
    "Chennai",
    "Kolkata",
    "Pune",
    "Ahmedabad",
    "Jaipur",
    "Lucknow",
    "Kochi",
    "Varanasi",
    "Chandigarh",
    "Indore",
)


@seo_bp.get("/sitemap.xml")
def dynamic_sitemap():
    base = current_app.config.get("APP_BASE_URL", "https://life-goals-tracker-gamma.vercel.app").rstrip("/")
    urls = [
        f"{base}/",
        f"{base}/quiz",
        f"{base}/pricing",
        f"{base}/gurukul",
        f"{base}/blueprints",
        f"{base}/tools/brahma-muhurta-calculator",
        f"{base}/tools/pomodoro-tanpura",
        f"{base}/privacy",
        f"{base}/terms",
        f"{base}/security",
        f"{base}/roadmap",
        f"{base}/status",
        f"{base}/changelog",
    ]
    for city in INDIAN_CITIES:
        urls.append(f"{base}/tools/brahma-muhurta-calculator?city={city}")

    bps = GoalTemplate.query.filter_by(is_public=True).limit(200).all()
    for bp in bps:
        if bp.slug:
            urls.append(f"{base}/b/{bp.slug}")

    items = "\n".join(f"  <url><loc>{escape(u)}</loc><changefreq>weekly</changefreq></url>" for u in urls)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{items}\n"
        "</urlset>\n"
    )
    return Response(xml, mimetype="application/xml", headers={"Cache-Control": "public, max-age=3600"})


@seo_bp.get("/meta")
def dynamic_meta():
    path = (request.args.get("path") or "/").strip()
    base_url = current_app.config.get("APP_BASE_URL", "https://life-goals-tracker-gamma.vercel.app").rstrip("/")
    meta = {
        "title": "Sankalp — Calm Life Goals, Rituals & Focus OS",
        "description": "Timeless Indian philosophy meets modern goal tracking, daily Sadhana rituals, Dhyana focus sprints, and private Swadhyaya reflection.",
        "ogImage": f"{base_url}/og-preview.svg",
        "url": f"{base_url}{path if path.startswith('/') else '/' + path}",
    }

    if path.startswith("/share/"):
        token = path.split("/share/", 1)[1].split("?", 1)[0].strip("/")
        goal = Goal.query.filter_by(share_token=token).first() if len(token) >= 16 else None
        if goal:
            meta["title"] = f"{goal.title} — Sankalp Shared Goal"
            meta["description"] = f"{goal.progress}% complete ({goal.pillar.title()} pillar). Track intentional life goals calmly on Sankalp."
            meta["ogImage"] = f"/api/og/share/{token}.png"
    elif path.startswith("/b/"):
        slug = path.split("/b/", 1)[1].split("?", 1)[0].strip("/")
        bp = GoalTemplate.query.filter_by(slug=slug, is_public=True).first()
        if bp:
            meta["title"] = f"{bp.title} — Sankalp Blueprint"
            meta["description"] = (bp.description or bp.subtitle or f"{bp.duration_days}-day curated blueprint on Sankalp.")[:160]
            meta["ogImage"] = f"/api/og/blueprint/{slug}.png"
    elif path.startswith("/pricing"):
        meta["title"] = "Pricing & Vidyarthi Scholarships — Sankalp"
        meta["description"] = "Forever-free core Life OS with zero ads. Optional Sankalp Plus in INR/UPI & USD plus student scholarships."
    elif path.startswith("/gurukul"):
        meta["title"] = "Gurukul Cohorts & Campus Workspaces — Sankalp"
        meta["description"] = "Join guided 14–40 day cohorts or launch a privacy-first Campus & Workplace wellness workspace."

    return jsonify(meta)
