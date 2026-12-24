import json
import urllib.request
import urllib.error
from flask import current_app


def send_email(to_email: str, subject: str, html_body: str, text_body: str = "") -> dict:
    """Send transactional email via Resend REST API when configured (zero extra deps)."""
    api_key = (current_app.config.get("RESEND_API_KEY") or "").strip()
    sender = (current_app.config.get("EMAIL_FROM") or "").strip()
    if not api_key or not sender or not to_email:
        return {"sent": False, "reason": "unconfigured"}

    payload = {
        "from": sender,
        "to": [to_email],
        "subject": subject,
        "html": html_body,
    }
    if text_body:
        payload["text"] = text_body

    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "Sankalp-App/2.2",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return {"sent": 200 <= resp.status < 300, "status": resp.status}
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {"sent": False, "reason": exc.__class__.__name__}
