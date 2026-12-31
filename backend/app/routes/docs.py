from flask import Blueprint, Response, jsonify

docs_bp = Blueprint("docs", __name__, url_prefix="/api")


def _openapi_spec() -> dict:
    return {
        "openapi": "3.0.3",
        "info": {
            "title": "Sankalp API",
            "version": "5.0.0",
            "description": (
                "REST API for Sankalp — Indian-heritage life goals, daily Sadhana rituals, "
                "Dhyana focus sprints, Swadhyaya journaling (with E2E encryption), TOTP 2FA, "
                "ethical billing, Gurukul cohorts, Campus/Workplace orgs, and public blueprints. "
                "Authenticate via JWT access tokens or Personal Access Tokens (Authorization: Bearer skp_...)."
            ),
        },
        "servers": [{"url": "/api", "description": "Active API server"}],
        "components": {
            "securitySchemes": {
                "BearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT or PAT (skp_...)",
                }
            }
        },
        "paths": {
            "/health": {"get": {"summary": "Service & DB health check", "responses": {"200": {"description": "OK"}}}},
            "/auth/register": {"post": {"summary": "Register account (accepts optional referralCode)", "responses": {"201": {"description": "Created"}}}},
            "/auth/login": {"post": {"summary": "Email/password sign-in (supports TOTP 2FA)", "responses": {"200": {"description": "OK"}}}},
            "/auth/2fa/setup": {"post": {"summary": "Generate RFC 6238 TOTP secret & otpauth URI", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/auth/2fa/verify": {"post": {"summary": "Verify 6-digit code & enable 2FA", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/auth/2fa/disable": {"post": {"summary": "Disable 2FA (password or valid code)", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/auth/providers": {"get": {"summary": "List enabled sign-in & push providers", "responses": {"200": {"description": "OK"}}}},
            "/auth/google": {"post": {"summary": "Verify Google Identity Services ID token", "responses": {"200": {"description": "OK"}}}},
            "/auth/referrals": {"get": {"summary": "Referral invite code, count, and unlocked skins", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/auth/tokens": {
                "get": {"summary": "List Personal Access Tokens", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}},
                "post": {"summary": "Create Personal Access Token (shown once)", "security": [{"BearerAuth": []}], "responses": {"201": {"description": "Created"}}},
            },
            "/auth/tokens/{token_id}": {
                "delete": {"summary": "Revoke a Personal Access Token", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}},
            },
            "/auth/export-all": {"get": {"summary": "Full GDPR account archive JSON", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/goals": {
                "get": {"summary": "List goals (paginated)", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}},
                "post": {"summary": "Create a goal", "security": [{"BearerAuth": []}], "responses": {"201": {"description": "Created"}}},
            },
            "/habits": {
                "get": {"summary": "List daily Sadhana habits", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}},
                "post": {"summary": "Create a habit (supports microVersion & stackTrigger)", "security": [{"BearerAuth": []}], "responses": {"201": {"description": "Created"}}},
            },
            "/journal": {
                "get": {"summary": "List Swadhyaya journal entries", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}},
                "post": {"summary": "Create a journal reflection (supports isEncrypted)", "security": [{"BearerAuth": []}], "responses": {"201": {"description": "Created"}}},
            },
            "/journal/export/markdown": {"get": {"summary": "Export journals as Obsidian/Notion Markdown", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "Markdown"}}}},
            "/billing/plans": {"get": {"summary": "Pricing catalog (INR/UPI, USD/Stripe, Student, B2B)", "responses": {"200": {"description": "OK"}}}},
            "/billing/status": {"get": {"summary": "Active plan tier & entitlements", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/billing/checkout": {"post": {"summary": "Create Razorpay order or Stripe Checkout session", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "Checkout created"}}}},
            "/billing/webhook/razorpay": {"post": {"summary": "HMAC-SHA256 verified Razorpay webhook", "responses": {"200": {"description": "Received"}}}},
            "/billing/webhook/stripe": {"post": {"summary": "HMAC-SHA256 verified Stripe webhook", "responses": {"200": {"description": "Received"}}}},
            "/billing/scholarship/apply": {"post": {"summary": "Apply for Vidyarthi student scholarship", "security": [{"BearerAuth": []}], "responses": {"201": {"description": "Recorded"}}}},
            "/gurukul/cohorts": {
                "get": {"summary": "List guided Gurukul cohort programs", "responses": {"200": {"description": "OK"}}},
                "post": {"summary": "Host a new cohort program (moderated)", "security": [{"BearerAuth": []}], "responses": {"201": {"description": "Created"}}},
            },
            "/gurukul/cohorts/{slug}/enroll": {"post": {"summary": "Enroll in a cohort (free instant, paid gated)", "security": [{"BearerAuth": []}], "responses": {"201": {"description": "Enrolled"}}}},
            "/orgs/me": {"get": {"summary": "List joined Campus/Workplace organizations", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/orgs": {"post": {"summary": "Create a Campus/Workplace organization", "security": [{"BearerAuth": []}], "responses": {"201": {"description": "Created"}}}},
            "/orgs/join": {"post": {"summary": "Join an organization via inviteCode", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "Joined"}}}},
            "/orgs/{org_id}/analytics": {"get": {"summary": "Privacy-first aggregate org metrics (owner/admin)", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/events": {"post": {"summary": "Zero-PII cookieless funnel event counter", "responses": {"201": {"description": "Recorded"}}}},
            "/seo/sitemap.xml": {"get": {"summary": "Dynamic programmatic SEO sitemap", "responses": {"200": {"description": "XML"}}}},
            "/seo/meta": {"get": {"summary": "Dynamic Open Graph metadata resolver", "responses": {"200": {"description": "OK"}}}},
            "/ai/starter-bundle": {"post": {"summary": "Add tailored pillar goal + 2 micro-habits", "security": [{"BearerAuth": []}], "responses": {"201": {"description": "Created"}}}},
            "/ai/coach-chat": {"post": {"summary": "3-turn Swadhyaya Coach chat with 30d memory", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/templates": {"get": {"summary": "Public Blueprints gallery (?pillar=&category=&search=&sort=trending|newest)", "responses": {"200": {"description": "OK"}}}},
            "/blueprints": {"post": {"summary": "Publish a public creator blueprint", "security": [{"BearerAuth": []}], "responses": {"201": {"description": "Created"}}}},
            "/blueprints/{slug}/report": {"post": {"summary": "Report a public blueprint for moderation", "responses": {"201": {"description": "Reported"}}}},
            "/og/share/{token}.png": {"get": {"summary": "1200x630 PNG OG preview card with title text", "responses": {"200": {"description": "PNG"}}}},
            "/og/blueprint/{slug}.png": {"get": {"summary": "1200x630 PNG OG preview card with title text", "responses": {"200": {"description": "PNG"}}}},
            "/calendar/feed-info": {"get": {"summary": "Get subscribable webcal:// feed URL", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/calendar/feed/rotate": {"post": {"summary": "Rotate private webcal:// feed token", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/calendar/feed/{token}.ics": {"get": {"summary": "Live auto-updating iCalendar feed", "responses": {"200": {"description": "ICS"}}}},
            "/rooms/{slug}/react": {"post": {"summary": "Send silent room encouragement glyph", "security": [{"BearerAuth": []}], "responses": {"201": {"description": "Sent"}}}},
            "/rooms/{slug}/events": {"get": {"summary": "Poll live silent reactions since_id", "responses": {"200": {"description": "OK"}}}},
            "/admin/cohorts": {"get": {"summary": "Founder retention cohorts & funnelEvents (admin)", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
            "/admin/moderation": {"get": {"summary": "Moderation report queue (admin only)", "security": [{"BearerAuth": []}], "responses": {"200": {"description": "OK"}}}},
        },
    }


@docs_bp.get("/openapi.json")
def openapi_json():
    return jsonify(_openapi_spec())


@docs_bp.get("/docs")
def api_docs_html():
    spec = _openapi_spec()
    rows = []
    for path, methods in spec["paths"].items():
        for method, meta in methods.items():
            secured = "PAT / JWT" if meta.get("security") else "Public"
            rows.append(
                f"<tr><td class='m m-{method}'>{method.upper()}</td>"
                f"<td><code>/api{path}</code></td>"
                f"<td>{meta.get('summary', '')}</td>"
                f"<td><span class='badge {'b-sec' if meta.get('security') else ''}'>{secured}</span></td></tr>"
            )
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sankalp API Reference v{spec['info']['version']}</title>
<style>
  body{{font-family:system-ui,-apple-system,sans-serif;background:#faf6f0;color:#221d18;margin:0;padding:2rem 1.25rem;line-height:1.5}}
  .wrap{{max-width:960px;margin:0 auto}}
  h1{{margin:0 0 .35rem;font-size:1.75rem;color:#7a2e16}}
  .sub{{color:#6b5c4d;margin:0 0 1.25rem}}
  .card{{background:#fffdf9;border:1px solid #e7dacc;border-radius:14px;overflow:auto;box-shadow:0 6px 24px rgba(122,46,22,.06)}}
  table{{width:100%;border-collapse:collapse;font-size:.92rem}}
  th,td{{text-align:left;padding:.75rem .9rem;border-bottom:1px solid #f0e6da;vertical-align:top}}
  th{{background:#f5ede3;font-size:.78rem;text-transform:uppercase;letter-spacing:.05em;color:#6b5c4d}}
  code{{font-family:ui-monospace,SFMono-Regular,monospace;font-size:.85rem;color:#5d2614}}
  .m{{font-weight:700;font-size:.74rem;letter-spacing:.05em;width:72px}}
  .m-get{{color:#1d6d4e}} .m-post{{color:#b45309}} .m-delete{{color:#b91c1c}} .m-patch{{color:#6d28d9}}
  .badge{{display:inline-block;padding:.15rem .5rem;border-radius:999px;font-size:.72rem;background:#eee6dc;color:#5b4d3f}}
  .b-sec{{background:#fdebd3;color:#8a4400}}
  a{{color:#b45309;font-weight:600;text-decoration:none}}
</style></head>
<body><div class="wrap">
  <h1>Sankalp API Reference <small style="font-weight:500;font-size:1rem;color:#8c6a4a">v{spec['info']['version']}</small></h1>
  <p class="sub">{spec['info']['description']}</p>
  <p style="margin:0 0 1rem">Machine-readable spec: <a href="/api/openapi.json">/api/openapi.json</a></p>
  <div class="card"><table><thead><tr><th>Method</th><th>Endpoint</th><th>Description</th><th>Auth</th></tr></thead>
  <tbody>{''.join(rows)}</tbody></table></div>
</div></body></html>"""
    return Response(html, mimetype="text/html")
