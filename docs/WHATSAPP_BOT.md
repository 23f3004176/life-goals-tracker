# WhatsApp Cloud API Adapter Guide (Optional)

Sankalp ships with a working Telegram bot webhook parser (`backend/app/routes/integrations.py`). To connect an official **Meta WhatsApp Business Cloud API** number later, wire a thin webhook adapter that reuses the same command logic (`done <habit>`, `focus 25`, `status`):

## 1. Prerequisites (External)
- Meta Developer App with **WhatsApp Business** product enabled
- Permanent System User access token (`WHATSAPP_ACCESS_TOKEN`)
- Phone Number ID (`WHATSAPP_PHONE_NUMBER_ID`)
- Verify token (`WHATSAPP_VERIFY_TOKEN`)
- Approved outbound template name for morning/evening nudges (required outside Meta's 24-hour user-reply window)

## 2. Webhook Verification (`GET /api/integrations/whatsapp/webhook`)
```python
if request.args.get("hub.mode") == "subscribe" and request.args.get("hub.verify_token") == os.getenv("WHATSAPP_VERIFY_TOKEN"):
    return request.args.get("hub.challenge", ""), 200
return "Forbidden", 403
```

## 3. Inbound Message Mapping (`POST /api/integrations/whatsapp/webhook`)
1. Verify `X-Hub-Signature-256` against your Meta App Secret using `hmac.compare_digest`.
2. Extract `entry[0].changes[0].value.messages[0].from` (phone E.164) and `text.body`.
3. Look up the linked user, pass `text.body` into the same command handler used by Telegram, and send a reply via:
   `POST https://graph.facebook.com/v20.0/{WHATSAPP_PHONE_NUMBER_ID}/messages`

## 4. Security Checklist
- Store tokens only as Render/server environment secrets.
- Rate-limit inbound webhooks and reject invalid HMAC signatures with `403`.
- Never log raw user phone numbers or message contents in structured access logs.
