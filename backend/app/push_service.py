import json
from flask import current_app
from .models import PushSubscription


def send_web_push_to_user(user_id: int, title: str, body: str, url: str = "/app/sadhana") -> int:
    """Send Web Push notifications via optional pywebpush when VAPID keys are configured.

    Returns count of successfully dispatched messages. Cleanly returns 0 when unconfigured.
    """
    vapid_private = current_app.config.get("VAPID_PRIVATE_KEY", "").strip()
    vapid_public = current_app.config.get("VAPID_PUBLIC_KEY", "").strip()
    vapid_subject = current_app.config.get("VAPID_SUBJECT", "mailto:hello@sankalp.app").strip()
    if not vapid_private or not vapid_public:
        return 0
    try:
        from pywebpush import webpush, WebPushException
    except ImportError:
        return 0

    subs = PushSubscription.query.filter_by(user_id=user_id).all()
    if not subs:
        return 0

    payload = json.dumps({"title": title, "body": body, "url": url})
    sent = 0
    for sub in subs:
        try:
            webpush(
                subscription_info={
                    "endpoint": sub.endpoint,
                    "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                },
                data=payload,
                vapid_private_key=vapid_private,
                vapid_claims={"sub": vapid_subject},
                ttl=3600,
            )
            sent += 1
        except WebPushException:
            continue
        except Exception:
            continue
    return sent
