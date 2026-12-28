# Telegram Quick-Log Bot Setup

Sankalp ships with a built-in Telegram webhook endpoint (`POST /api/integrations/telegram/webhook`) protected by constant-time `X-Telegram-Bot-Api-Secret-Token` validation.

## Supported Commands

- `/start SK-XXXXXX` — Link your Telegram chat to your Sankalp account
- `/today` — List today's Sadhana habits with completion status
- `done <habit>` — Mark a matching habit complete for today (in your configured timezone)
- `win: <note>` — Append a quick victory to today's Swadhyaya journal

## 5-Minute Live Setup

1. Open **@BotFather** on Telegram and run `/newbot` to get your `TELEGRAM_BOT_TOKEN`.
2. Generate a random webhook secret locally:
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
3. Add both environment variables to your backend host (e.g., Render dashboard):
   - `TELEGRAM_BOT_TOKEN=<token from BotFather>`
   - `TELEGRAM_WEBHOOK_SECRET=<your random secret>`
4. Register the webhook with Telegram:
   ```bash
   curl -X POST "https://api.telegram.org/bot<TELEGRAM_BOT_TOKEN>/setWebhook" \
     -H "Content-Type: application/json" \
     -d '{
       "url": "https://<YOUR_BACKEND_HOST>/api/integrations/telegram/webhook",
       "secret_token": "<TELEGRAM_WEBHOOK_SECRET>"
     }'
   ```
5. In Sankalp, open **Settings → Telegram Quick-Log**, click **Generate Link Code**, and send `/start SK-XXXXXX` to your bot.

> Until `TELEGRAM_BOT_TOKEN` and `TELEGRAM_WEBHOOK_SECRET` are configured, the webhook safely returns `503` and no data is exposed.
