# Sankalp v3.1.0 — Launch & Growth Kit

Everything you need to take Sankalp public, kill cold starts, turn on optional cloud channels, and share it across **Product Hunt, Show HN, Reddit, Instagram Reels, and WhatsApp**.

## 1. Zero-Cold-Start Checklist (Highest Conversion Lever)

If a Product Hunt or Reel visitor hits a 30–60s free-tier wake-up delay, most bounce immediately. Before a major launch:

1. **Always-on backend:** Upgrade Render (`plan: starter`, ~\$7/mo) or move to Fly.io / Railway / Cloud Run (`min-instances=1`).
2. **Custom domain:** Point e.g. `sankalp.life` or `sankalpos.in` at Vercel (frontend) and `api.sankalp.life` at your backend, then update `CORS_ORIGINS` and `APP_BASE_URL`.
3. **Optional live environment keys:**
   - `GEMINI_API_KEY` — upgrades Smart Plan Decomposer & Weekly Samiksha narrative to live Gemini output.
   - `RESEND_API_KEY`, `EMAIL_FROM`, `APP_BASE_URL` — activates password-reset, email verification, and **Magic Link** sign-in.
   - `GOOGLE_CLIENT_ID` — reserved for enabling Google One-Tap OAuth in the console.
   - `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT` — activates real PWA Web Push reminders (generate via `npx web-push generate-vapid-keys`).
   - `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET` — activates Telegram quick-log (`docs/TELEGRAM_BOT.md`).
   - `SENTRY_DSN` — activates live backend exception monitoring.
4. **Privacy-first funnel analytics (Plausible / Umami):** Add your `<script defer src="..."></script>` snippet to `frontend/index.html`. The app automatically emits zero-cookie events via `frontend/src/utils/telemetry.js`:
   - `guest_mode_started`
   - `story_shared` (`wrapped`, `year_in_pixels`)
   - `room_joined`
   - `blueprint_adopted`

## 2. Dynamic Social Preview Cards (WhatsApp / X / LinkedIn)

When sharing `/share/:token`, `/b/:slug`, or `/app/challenges` inside WhatsApp or X, Vercel serves your SPA HTML. For per-link dynamic OG thumbnails, add a lightweight Vercel Edge Middleware / Serverless Function that fetches `/api/blueprints/<slug>` or `/api/public/goals/<token>` and injects `<meta property="og:title">` and `<meta property="og:description">`.

## 3. Ready-to-Post Launch Copy

### Product Hunt / Show HN Tagline
> **Sankalp — An anti-hustle calm Life OS rooted in Indian wisdom**
> Balance Dharma, Artha, Kama & Moksha with silent co-focus rooms, procedural Tanpura/rain soundscapes, gentle grace-day streaks, and shareable creator blueprints.

### 30-Second Instagram Reel / YouTube Short Script
1. **0–5s:** *"Tired of productivity apps that make you feel guilty?"* → Show the **60-Second Purushartha Balance Quiz** on `/`.
2. **5–12s:** Tap 4 answers → reveal **9:16 Story Card** + native share sheet.
3. **12–20s:** Open **Smart Plan** → type `"Prepare calmly for UPSC"` → 5 milestones + 2 daily rituals created in 1 click.
4. **20–30s:** Join **Dhyana Sabha** silent co-focus room, slide **Tanpura + Monsoon Rain** on, ring the temple bell. *"Free core. No ads. Link in bio."*

### Target Communities
- **Global:** Product Hunt, Hacker News (`Show HN`), `r/getdisciplined`, `r/productivity`, `r/selfhosted`, `r/SideProject`
- **India:** `r/developersIndia`, `r/india`, `r/UPSC`, `r/JEENEETards`, Telegram/WhatsApp study circles using shareable **`/b/:slug` blueprints**
