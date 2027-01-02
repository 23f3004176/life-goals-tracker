# Changelog

All notable changes to **Sankalp (संकल्प) — Life Goals Tracker** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [5.5.0] — 2027-01-02

### Improved & Fixed
- **Focus Timer Viewport Safety (`FocusTimerModal.vue`, `app.css`):** Rebuilt the Dhyana Focus Timer as a `calc(100dvh - 28px)` flex modal with a fixed header (`×` always visible), scrollable body with a collapsible **Nada Ambient Soundscape** accordion (so the full timer fits on one screen on `720p` laptops & mobile), and fixed footer (`Begin Focus`, `Reset`, `Close` always reachable). Also upgraded `.modal-backdrop` / `.modal-card` globally to `align-items: safe center` and `100dvh`.
- **365-Day Sadhana Calendar & Year Grid (`SadhanaHeatmap.vue`, `HeritageIcon.vue`):** Redesigned the plain rectangle strip into a calm, attractive dual-mode component featuring a default **Monthly Calendar** (`< Month Year >`, `Today`, color-coded day tiles, check-in count badges, click-to-inspect day readout), an aligned **53-week Year Grid** with month & weekday labels (zero ragged left edge), and summary pills (`total`, `active days`, `best run`). Added `chevron-left`, `chevron-right`, and `chevron-down` icons.
- **Sidebar Toggle Relocation (`AppShell.vue`):** Moved `#desktop-sidebar-toggle` from the topbar directly into `.sidebar-top` beside the `Sankalp` crest (and centered cleanly beneath the circular logo in collapsed rail mode), keeping the topbar ultra-calm and uncluttered.

## [5.4.0] — 2027-01-02

### Fixed & Polished
- **Typography Overhaul (`theme.css`, `app.css`):** Replaced shouting all-caps `Cinzel` on headings with natural-case `Cormorant Garamond` (`h1, h2`) and crisp `Plus Jakarta Sans` (`h3–h5`, KPI numbers), reserving `Cinzel` for the brand crest and ceremonial accents. Defined missing `--font-heading` token.
- **Dark Mode Contrast & Mobile Bottom Nav (`theme.css`, `AppShell.vue`, `app.css`):** Brightened dark-mode `--text-muted` (`#b5a38c`) and borders for AA readability, improved `.btn-peacock:disabled` contrast, and replaced the broken `:global([data-theme='dark'])` rule on `.mobile-bottom-nav` with theme-aware `color-mix()` glass so the mobile bottom bar renders seamlessly in dark mode and all 7 skins.
- **Topbar Spacing & Tablet Safety (`AppShell.vue`):** Converted `.topbar` from a rigid 3-column grid to a balanced flex row so `Quick Jump ⌘K` never collides with `Focus`, added a crisp `2px` cutout border to `.notif-badge`, and shifted `.topbar-lang` into the sidebar below `1140px` so `"Samiksha"` never truncates at `1024px`.
- **Dashboard Vertical Rhythm & Symmetry (`DashboardView.vue`, `DinacharyaStrip.vue`, `AkhandDiya.vue`):** Fixed the `0px` collision between `Today's Sadhana Rituals`, the `Kshama · Gentle Comeback` banner, and `DinacharyaStrip`, upgraded `.tapasya-bar` to a height-matched dynamic 2/3-column grid (no empty 3rd slot when `nextBadge` is hidden), upgraded *60-Second Swadhyaya* to a comfortable 2-row `<textarea>` with `Cmd/Ctrl+Enter` submit, and refined mobile *Prarambh* header stacking.
- **Landing Mobile Header, CTAs & Trust Pills (`LandingView.vue`):** Fixed `.nav-inner` overriding `.container` horizontal padding, compacted the mobile crest so logo + language picker + theme icon share one clean row above equal-width `Sign In` / `Start Free` buttons, paired secondary hero CTAs side-by-side so the sunrise *jharokha* peeks above the fold, and replaced orphan `•` bullet dots with sleek pill tags.
- **Goal Cards & Analytics (`GoalCard.vue`, `AnalyticsView.vue`, `FocusRoomsView.vue`):** Kept `Pillar`, `Priority`, and `Overdue` badges on one crisp row in 3-column goal cards, moved the `Asia/Kolkata` timezone inline inside the *Drishti* subtitle, and matched global sprint banner spacing.

## [5.3.2] — 2027-01-01

### Fixed
- **Modal Keyboard Dismissal (`GoalDecomposerModal.vue`, `TemplatesView.vue`):** Wired `Escape` key closing on both the *Smart Plan Decomposer* and *Publish a Creator Blueprint* modals (honoring busy/saving states).
- **Accessibility (`TemplatesView.vue`):** Added `aria-label="Close modal"` and `role="dialog" aria-modal="true"` to the *Publish a Creator Blueprint* modal, plus uniform `42px` heights on its `Pillar` and `Duration` inputs.
- **Drawer Stat Label Symmetry (`GoalDetailDrawer.vue`):** Styled `.meta-box label` identically to `.meta-box span` so `STATUS`, `TARGET DATE`, and `PROGRESS` share matching uppercase muted typography.
- **Focus Timer Layering (`FocusTimerModal.vue`):** Raised `.ft-backdrop` `z-index` from `960` to `1050` so it layers cleanly above `GoalDetailDrawer` (`980`) and standard modals (`1000`).
- **Form Slider & Select Alignment (`GoalFormModal.vue`, `GoalDecomposerModal.vue`):** Vertically centered the `Progress` range slider with sibling inputs and matched the `Time Horizon` select height to `40px`.

## [5.3.1] — 2027-01-01

### Fixed
- **Admin Console Accessibility (`AdminView.vue`):** Added explicit `aria-label` attributes to all 3 unlabeled `<select>` controls inside the *Wisdom & Blueprints* tab (`Quote pillar`, `Blueprint pillar`, `Blueprint category`).
- **Goals List Table (`GoalsView.vue`):** Added `white-space: nowrap` on the `STATUS` column cell so `"In Progress"` renders cleanly on a single line.
- **README Badge Accuracy:** Updated the Celery badge from `5.4` to `5.7` to match `backend/requirements.txt`.

## [5.3.0] — 2027-01-01

### Fixed
- **Journal Mobile `360×800` Overflow:** Fixed the `11px` horizontal overflow on `/app/journal` by allowing the Swadhyaya Coach badge to wrap gracefully (`.j-wrap-badge`), removing rigid `min-width` constraints, and making the mood dropdown full-width on `<= 520px`.
- **Dashboard `DinacharyaStrip` Alignment:** Kept `Edit →` pinned top-right opposite the heading, switched to a crisp 4-column desktop / 2-column tablet / 1-column mobile grid, and placed `←` / `→` slot move buttons neatly bottom-right so wrapped ritual titles stay easy to read.
- **Dashboard `Quick Rituals` Symmetry:** Added the 6th tile (**Swadhyaya** → `/app/journal`) to complete a balanced `2×3` grid with zero orphan empty slot.
- **Settings Alignment Across All 5 Tabs:** Fixed `.card-title-row` flex sizing (`flex: 1 1 220px; min-width: 0` + `flex-shrink: 0` trailing controls) so right-hand badges and buttons (`Open Public Profile →`, `0 / 3 joined`, `Off`/`Active`) align cleanly on the title row; right-aligned `Smart Browser Reminders` status badge to match `Telegram` and `2FA`.
- **Challenges `Sangha Circles` Symmetry:** Aligned `Create a Private Circle` and `Join With Invite Code` input rows onto the exact same bottom baseline (`margin-top: auto`) and preserved natural-case `"e.g., AB12CD34"` placeholder text.

### Updated
- **All 7 Open Dependabot PRs Resolved:** Merged `#22` (`vite 8.4.6`), `#24` (`vue-router 5.7.7`), `#25` (`pytest-cov >=7.1.0,<8.0`), and `#27` (`python-dotenv 1.2.5`); landed conflicting adjacent-line bumps from `#21` (`celery 5.7.0`), `#23` (`redis >=8.2.1,<9.0`), and `#26` (`gunicorn 27.0.1`) cleanly in `backend/requirements.txt`.
- **PWA Cache:** Bumped service worker cache to `sankalp-shell-v8`.

## [5.2.0] — 2027-01-01

### Added
- **In-Workspace Calm Tab Transition Veil (`AppShell.vue`):** Eliminated the frozen blank gap when switching tabs. Every `/app/*` route click immediately displays a glowing top progress beam plus a serene centered lotus card (`Opening Daily Sadhana…` with a contextual Vedantic whisper and animated progress line), gracefully cross-fades views with `<transition name="page-turn" mode="out-in">`, and holds a calm `240ms` dwell to prevent jarring flicker.
- **Hover & Focus Route Prefetching (`AppShell.vue`):** Added `prefetchRoute()` on sidebar and mobile bottom-nav `pointerenter` / `focus` events so lazy chunks begin warming before the click lands.
- **Streamlined Topbar Utilities Menu (`⋯`):** Consolidated secondary controls (`Mute/Enable chimes`, `Keyboard shortcuts (?)`, `App Preview Tour`, and `Public Home Page`) into a clean popover menu with new `more` and `help` icons in `HeritageIcon.vue`.
- **Unit Test Coverage (`loader.spec.js`):** Added Vitest assertions for the `⋯` utilities popover and the live `route-veil` tab transition dwell & settle flow.

### Improved
- **Serene 3-Zone *Ekagrata* Topbar (`AppShell.vue`, `LanguagePicker.vue`):** Fixed the `Gurukul Cohorts & Orgs` collision against the language picker by switching to a balanced `1fr / center / 1fr` desktop grid: concise single-line sanctuary title on the left (redundant `"ॐ संकल्प"` shown only on mobile `<= 960px`), centered `Quick Jump ⌘K` command bar, and a calm 5-control `36px`-uniform right cluster (`Focus` · compact `अ` Language picker · `Theme` · `Notifications` · `⋯`).
- **Unified Cross-View Header & Toolbar Alignment (Gestalt Law of Similarity):**
  - Standardized `.page-head` in `app.css` (`align-items: flex-start`, `flex: 1 1 260px; min-width: 0`).
  - Fixed header action wrapping in `SadhanaView` (`+ Add Ritual` top-right, pillar filter tabs below), `JournalView` (compact top-right action buttons + full-width balanced search bar), `AnalyticsView` (timezone pill beside subtitle, aligned `Pixels` / `Story Card` / `Refresh`), and `TemplatesView` (`+ Publish Blueprint` top-right, full-width search + pillar tabs below).
  - Harmonized `GurukulView` pillar badges from harsh ALL-CAPS to soft capitalized pills; removed the duplicate top-right `App Preview Tour` button in `SettingsView`; tightened `DashboardView` KPI sub-labels to single-line width; aligned `FocusRoomsView` intention input and session select heights (`42px`).
- **Immediate Route Progress (`App.vue`, `RouteProgress.vue`):** Removed the `80ms` start delay and added a `180ms` fluid settle sweep.
- **PWA Cache:** Bumped service worker cache to `sankalp-shell-v7`.

## [5.1.0] — 2027-01-01

### Added
- **Calm, Psychology-Backed Waiting Experience (`SankalpLoader.vue`):** Replaced generic gray shimmer boxes and the alarming server wake-up toast with a serene, heritage loading system grounded in waiting-time psychology (*occupied time feels shorter*, *uncertainty feels longer*, *reduced physiological arousal*):
  - **Prana Pause Cold-Start Card (`variant="wakeup"`):** Features a gentle 4-4-4-4 breathing halo, smooth asymptotic progress bar, clear stage progression (`Opening…` → `Waking the server from rest…` → `Almost ready…`), rotating Sanskrit *Subhashita*, and a **Minimize** toggle that collapses into a quiet corner pill (`Waking sanctuary · 12s`).
  - **Layout-Matched Skeletons:** Wired `variant="dashboard" | "cards" | "table" | "split" | "minimal"` across every view (`Dashboard`, `Goals`, `Sadhana`, `Journal`, `Analytics`, `Settings`, `Admin`, `Focus Rooms`, `Challenges`, `Gurukul`, `Pricing`, `Blueprints Gallery`, `Blueprint Public`, `Public Profile`, and `Shared Goal`) to prevent CLS layout jumps while keeping the mind softly engaged.
  - **Frame-0 Dark-Aware Boot Splash (`index.html`):** Pre-paint theme detection (`sankalp_theme === 'dark'`) eliminates white flashes for dark-mode users and shows a warm lotus crest instantly before JS mounts.
  - **Upgraded Route Progress Beam (`RouteProgress.vue`):** Softly glowing `gold → saffron → sindoor` beam with fluid easing across route transitions.
- **Unit Test Coverage (`loader.spec.js`):** Added Vitest tests covering all `SankalpLoader` variants, `wakeup` stage progression & minimize/expand flow, `RouteProgress`, and the `GoalsView` `Export ▾` dropdown menu (click, Escape, and outside-click dismissal).

### Improved
- **Progressive Disclosure & Visual Calm (Hick's Law):**
  - **`GoalsView` Header & Filters:** Collapsed 5 separate export buttons (`CSV`, `JSON`, `.ics`, `Background CSV`, `Print`) into one tidy **`Export ▾`** dropdown menu beside `Smart Plan` and `+ New Sankalp`; reorganized the filter bar into two calm, aligned rows (search + Reset + view switcher; compact filter chips).
  - **`DashboardView` Header:** Moved the `Day-1 Calm Focus Mode` toggle out of a full-width banner card into a compact header pill (`#dashboard-calm-focus-toggle`), giving immediate above-the-fold clarity to rituals and Akhand Diya.
  - **`AdminView` KPI Sub-labels:** Prevented awkward two-line wrapping inside KPI cards (`white-space: nowrap`, ellipsis overflow).
- **PWA Cache:** Bumped service worker cache to `sankalp-shell-v6`.

## [5.0.4] — 2027-01-01

### Fixed
- **Undefined `--bg-surface-muted` CSS Variable:** Defined `--bg-surface-muted: var(--bg-inset)` in `theme.css`, restoring muted surface card contrast across `GuestWorkspaceView`, `PurusharthaQuiz`, `SoundscapeMixer`, `GoalDecomposerModal`, `AnalyticsView`, and `ChallengesView` in both light and dark modes.
- **Guest Workspace Mobile Overflow:** Fixed the `38px` horizontal overflow on `360×800` in `GuestWorkspaceView.vue` (`flex-wrap`, compact header crest/pills, proper container side padding).
- **Admin Console Craft:** Fixed singular/plural wording (`1 admin`, `1 goal`), tightened `.tabs-bar .tab-btn` padding so all 8 tabs fit cleanly on a single row at `1280px`, and trimmed `1.5px` off sidebar `.nav-item` vertical padding so even Admin's 11-item sidebar fits on `1280×720` with zero clipping.
- **Accessibility & Badge Polish:** Added `aria-label` attributes to every remaining unlabeled input/checkbox/icon button across `GuestWorkspaceView`, `BlueprintsGalleryView`, `GurukulView`, and `SettingsView` (PAT label); fixed natural casing on `PurusharthaQuiz` pillar badges; merged duplicate `"Toggle sidebar rail"` rows in `ShortcutsModal` via `shortcuts.js`.
- **SEO & PWA Cache:** Added `/security`, `/roadmap`, and `/status` to dynamic `sitemap.xml` (`seo.py`) and bumped service worker cache to `sankalp-shell-v5`.

## [5.0.3] — 2027-01-01

### Improved
- **Zero-Clip Sidebar Navigation:** Tightened sidebar vertical rhythm, grouped `Tour` and `Sign Out` into a compact 2-column footer row (stacking cleanly in collapsed `76px` mode), and hid the duplicate desktop language picker (kept in the topbar on desktop and revealed inside the mobile drawer at `<= 480px`). All 10 navigation items now fit without clipping on `1280×860`, `1280×720`, and `360×800`.
- **Dashboard & Sadhana Visual Craft:** Restructured `Prarambh` onboarding steps vertically for equal card heights and balanced text wrapping; widened the `Sadhana` ritual column with cleaner stacked `Cue:` / `Floor:` metadata and tabular numbers; refined `Goals` filter bar spacing and shortened `Settings` timezone labels (`IST · Asia/Kolkata (+5:30)`) so they never truncate behind the dropdown chevron.
- **Typography, Badges & Contrast:** Added `text-wrap: balance` on `h1`/`h2` to eliminate single-word headline orphans; scoped `text-transform: capitalize` strictly to pillar, priority, and mood badges so mixed badges (`↑ +100% vs last week`, `Linked to ...`, `↑ +100% rituals vs prior week`) keep natural casing; brightened the landing wisdom quote attribution; added `font-variant-numeric: tabular-nums` on KPIs, XP, and timers.
- **Cross-Browser Safari & Mobile Polish:** Added `-webkit-backdrop-filter` prefixes across `app.css`, `CommandPalette.vue`, `ShortcutsModal.vue`, and `FocusTimerModal.vue`; lifted both `ToastStack` and `PwaInstallPrompt` above the 5-tab mobile bottom navigation bar with safe-area padding.
- **Accessibility & Command Palette:** Added a keyboard-accessible **Skip to main content** link (`#main-content`) in `AppShell.vue`, linked `GoalDetailDrawer` Status `<select>` to an explicit `<label>`, and added **Gurukul**, **Pricing**, **Toggle Sidebar (`[ / Ctrl+B`)**, and **Keyboard Shortcuts (`?`)** to `CommandPalette.vue`.

## [5.0.2] — 2026-12-31

### Added
- **Collapsible Desktop Sidebar Toggle:** Added a persistent desktop sidebar collapse/expand button (`#desktop-sidebar-toggle`) in `AppShell.vue` with a new `panel-left` icon in `HeritageIcon.vue`, smoothly transitioning between the `268px` full rail and a `76px` centered icon rail (`localStorage` key `sankalp_sidebar_collapsed`) on viewports `> 960px` while leaving mobile drawer navigation (`<= 960px`) untouched.
- **Keyboard Shortcuts & Accessible Tooltips:** Wired `[` and `Ctrl/Cmd+B` (honoring `sankalp_shortcuts_enabled` and ignoring editable inputs) to toggle the sidebar, updated `ShortcutsModal.vue` via `SHORTCUT_GROUPS`, and added ARIA labels/state (`aria-expanded`, `aria-controls`) plus hover tooltips for every collapsed rail control.
- **Test Coverage:** Added Vitest assertions for `[`, `Ctrl+B`, and `AppShell` collapse persistence in `v500.spec.js`, plus Playwright width/shortcut/mobile-visibility checks in `scripts/e2e_smoke.py`.

### Fixed
- **Telemetry Beacon URL:** Changed `telemetry.js` from `` `${resolveApiUrl()}/events` `` to `resolveApiUrl('/events')`, fixing a double-slash `/api//events` path on first-party cookieless event beacons.

## [5.0.1] — 2026-12-31

### Fixed
- **ToggleSwitch Hardening & Sync:** Simplified `ToggleSwitch.vue` to read `props` directly with `appearance: none`, `box-sizing: border-box`, `touch-action: manipulation`, and `pointer-events: none` on the thumb; synced `sankalp:shortcuts-changed` between `ShortcutsModal.vue` and `SettingsView.vue`, switched `toggleDigestSetting()` to use explicit `nextVal`, and added tactile toast confirmations on accessibility toggles.
- **2-Minute Busy-Day Floor Visibility:** Seeded `micro_version` and `stack_trigger` defaults in `seed.py` and added clear `"2 min gentle ..."` fallback copy inside `SadhanaView.vue` when a habit lacks a custom floor.
- **Double-Submit Guard on Sadhana Form:** Declared missing `savingHabit` ref with `try/finally` in `SadhanaView.vue`.
- **Encrypted Journal Edit Flow:** `JournalView.vue` now prompts local unlock before editing locked entries, preloads decrypted plaintext with E2E encryption enabled when unlocked, and clarifies that entry titles stay unencrypted for search.
- **Paid Gurukul Cohort Checkout & Webhook Replay Protection:** `POST /api/billing/checkout` now supports `cohortSlug` with automatic `CohortEnrollment` creation inside `_activate_subscription()`, and `stripe_webhook()` enforces a 5-minute timestamp replay window (`±300s`).
- **Razorpay Checkout SDK Modal:** `PricingView.vue` now loads `checkout.razorpay.com/v1/checkout.js` dynamically and opens the native Razorpay popup once merchant keys are configured.
- **Vercel Crawler Meta Proxy & PNG Unicode Fallback:** Moved `og-meta.js` to root `api/og-meta.js`, added social-crawler user-agent rewrites for `/share/:token` and `/b/:slug` in `vercel.json`, added non-ASCII fallback headlines in `og_png.py`, bumped `sw.js` cache to `sankalp-shell-v4`, and documented all billing/integration env vars in `render.yaml` and `.env.example`.

## [5.0.0] — 2026-12-31

### Added
- **Global Keyboard Shortcuts & Accessible Toggle Switches:** Reusable `ToggleSwitch.vue` (`role="switch"`, `Space`/`Enter`, reduced-motion safe), global shortcuts engine (`shortcuts.js` — `?`, `g d`, `g g`, `g s`, `g j`, `g r`, `g c`, `g u`, `g a`, `g ,`, `f`, `t`, `m`, `n`, `Shift+P`, `Esc`), and `ShortcutsModal.vue` cheat-sheet with live on/off toggle.
- **RFC 6238 TOTP Two-Factor Authentication:** Pure-stdlib `backend/app/totp.py` with `POST /api/auth/2fa/setup`, `/verify`, `/disable`, login `requiresTotp` challenge step in `LoginView.vue`, and 2FA controls inside Settings → Data & Security.
- **Ethical Monetization, Pricing & Scholarships (`/pricing`):** `Subscription` model, `GET /api/billing/plans` & `/status`, real Razorpay (INR/UPI) & Stripe (USD) checkout (`POST /api/billing/checkout` returning graceful `503` preview mode when merchant keys are unset), constant-time HMAC-SHA256 webhooks (`/webhook/razorpay`, `/webhook/stripe`), Vidyarthi student scholarships (`POST /api/billing/scholarship/apply`), and `PricingView.vue` with currency/interval `ToggleSwitch`es.
- **Gurukul Cohort Marketplace & Privacy-First B2B Orgs (`/gurukul`, `/app/gurukul`):** `CohortProgram`, `CohortEnrollment`, `Organization`, `OrganizationMember` models, moderated cohort creation (`15%` platform fee transparency), and `GET /api/orgs/<id>/analytics` aggregate metrics strictly excluding private journals and goal text.
- **Client-Side Zero-Knowledge Journal Encryption & Print Book:** Browser-native `crypto.js` (`PBKDF2` + `AES-256-GCM`) with `isEncrypted` DB flag, inline unlock prompt in `JournalView.vue`, and **"Print Annual Book"** archival print action.
- **First-Party Cookieless Funnel Telemetry & Programmatic SEO:** `FunnelEvent` allowlisted ingestion (`POST /api/events`), Admin Cohorts `funnelEvents` display, dynamic `GET /api/seo/sitemap.xml` (14 Indian cities + public blueprints), `GET /api/seo/meta`, optional Vercel edge meta injector (`frontend/api/og-meta.js`), and real `5×7` bitmap headline/subtitle rendering in `og_png.py`.
- **Day-1 Calm Focus, 2-Minute Floor & Accessibility Modes:** Persistent `Day-1 Calm Focus Mode` toggle in `DashboardView.vue` (plus modular `DinacharyaStrip.vue` extraction), `2-Minute Busy-Day Floor Mode` toggle in `SadhanaView.vue`, plus `[data-contrast='high']` & `[data-motion='reduced']` toggles hydrated on boot and surfaced in Settings → Atmosphere.
- **Database Migration & Test Coverage:** Alembic migration `c8f2a4b6d901` (round-trip tested `upgrade → downgrade → upgrade`), OpenAPI docs bumped to `5.0.0`, backend `21/21` pytest (`80.62%` cov), frontend `44/44` Vitest, and expanded Playwright E2E checks.

## [4.0.0] — 2026-12-30

### Fixed
- **AudioContext Leak in Temple Bell:** Cached singleton `bellCtx` inside `soundscape.js` so repeated chimes never exhaust browser audio contexts.
- **Magic-Link Guest Migration:** `LoginView.vue` now runs `migrateGuestDataToAccount()` after passwordless magic-link and Google Sign-In confirmation.
- **Immediate PAT Revocation:** Removed stale `flask.g` caching inside `_resolve_pat_user()` so revoked Personal Access Tokens return `401` immediately even inside shared app contexts.

### Added
- **Community Blueprints Gallery (`/blueprints` & `/blueprints/:category`):** Public searchable gallery with pillar/category/sort filtering, moderation reporting (`POST /api/blueprints/<slug>/report`), keyword/spam filter (`moderation.py`), and 1-click Adopt.
- **Raster PNG Social Preview Cards:** Pure-stdlib `1200×630` PNG generator (`og_png.py`) powering `GET /api/og/share/<token>.png` and `GET /api/og/blueprint/<slug>.png` (zero Pillow/Cairo dep).
- **Kshama (Gentle Comeback) & Live Dinacharya Flow:** Zero-shame comeback card with 1-tap 2-minute floor completion, active time-of-day `"Now"` slot highlight, and `← / →` slot movers in `DashboardView.vue`.
- **3-Turn *Swadhyaya* Coach Chat & Tailored Starter Bundles:** `POST /api/ai/coach-chat` (recalling 30-day mood/focus/habit memory) and `POST /api/ai/starter-bundle` (1 goal + 2 micro-habits wired into `PurusharthaQuiz.vue`).
- **Live Co-Focus Reactions & Global Dawn Sprint:** Persistent ephemeral `RoomReaction` events (`POST /api/rooms/<slug>/react`, `GET /api/rooms/<slug>/events?since_id=`) polled every 5s, daily 06:00 AM IST sprint countdown, and Screen Wake Lock (`wakeLock.js`).
- **Soundscape Upgrades & Gentle PWA Install Prompt:** Added `Sandhya Dusk` & `Om Resonance` presets, interval singing-bowl selector (`Off / 5m / 10m / 15m`), `PwaInstallPrompt.vue` (shown only after completing a ritual), and `onErrorCaptured` global error boundary in `App.vue`.
- **Google Sign-In UI, `webcal://` Feed, Referrals & Unlockable Skins:** Dynamic GIS button on `LoginView.vue` (when `GOOGLE_CLIENT_ID` is configured), auto-syncing `GET /api/calendar/feed/<token>.ics` with rotation, `?ref=` referral tracking (`GET /api/auth/referrals`), and 3 unlockable heritage skins (*Mysore Sandalwood*, *Ladakh Slate*, *Hampi Sandstone*).
- **Personal Access Tokens & OpenAPI Reference:** Hashed `skp_...` PAT CRUD (`GET/POST/DELETE /api/auth/tokens`), `GET /api/openapi.json`, self-contained `GET /api/docs`, and `docs/WHATSAPP_BOT.md`.
- **Sabha Founder Cohorts & Moderation Queue:** `GET /api/admin/cohorts` (`D1/D7/D30`, retention %, referred signups, push opt-in, top blueprints) and `GET/PATCH /api/admin/moderation` wired into `AdminView.vue`, plus Alembic migration `b7e4c9a1d503`.
- **Ethical *Sankalp Dakshina* Pledge:** Transparent zero-ads forever-free card in `SettingsView.vue` noting optional future Razorpay/Stripe keys.

## [3.3.0] — 2026-12-29

### Fixed
- **Live Voice-to-Swadhyaya Fix:** Changed `Permissions-Policy` in `vercel.json` from `microphone=()` to `microphone=(self)`.
- **Public Profile Focus Minutes:** Fixed field mismatch (`totalFocusMinutes`) in `PublicProfileView.vue`.

### Added
- **Full Skeleton Loading Coverage:** Replaced remaining `.spinner` loaders in `GoalsView`, `AnalyticsView`, `ChallengesView`, `FocusRoomsView`, `AdminView`, `SharedGoalView`, and `BlueprintPublicView` with `.skeleton` shimmer cards.
- **Full Workspace 9-Language i18n:** Extended `i18n.js` (`en`, `hi`, `hinglish`, `mr`, `ta`, `te`, `bn`, `kn`, `gu`) across `DashboardView`, `GoalsView`, `SadhanaView`, `JournalView`, `ChallengesView`, `FocusRoomsView`, `AnalyticsView`, `TemplatesView`, and `SettingsView`.
- **Dynamic SVG OG Preview Cards:** Added `GET /api/og/share/<token>.svg` and `GET /api/og/blueprint/<slug>.svg` (1200×630 XML-safe heritage cards).
- **Obsidian / Notion Markdown Export:** Added `GET /api/journal/export/markdown` (YAML frontmatter) and download button in `JournalView`.
- **Daily *Dinacharya* Flow, Silent Reactions & Panchang:** Added 4-slot Morning/Afternoon/Evening/Night rhythm card in `DashboardView`, floating `🙏`/`🔥`/`🌸` reactions in `Dhyana Sabha`, and client-side Lunar Rhythm (Purnima/Amavasya/Ekadashi) + Vedic *Ritu* season in `BrahmaMuhurtaView`.
- **Trust & Live Status Pages:** Added `/security`, `/roadmap`, and live `/status` health-check pages + sitemap & footer links.
- **Multi-Viewport E2E Checks:** Verified zero horizontal overflow at `360×800` (mobile), `768×1024` (tablet), and `1920×1080` (TV/4K) in `scripts/e2e_smoke.py`.

## [3.2.0] — 2026-12-29

### Added
- **9 Indian Languages + Prominent LanguagePicker** (`en`, `hi`, `hinglish`, `mr`, `ta`, `te`, `bn`, `kn`, `gu`) mounted prominently in Landing header, Workspace topbar, Sidebar, Settings, and all public tools, updating `<html lang>`.
- **Speed & Perceived Performance** — Pure-stdlib `gzip` compression for API responses >= 1 KB, `immutable` cache headers for `/assets/*`, Vite vendor chunk splitting, top temple-gold `RouteProgress` navigation bar, and `.skeleton` shimmer loaders across Dashboard, Sadhana, and Journal.
- **Cross-Browser & Universal Device Polish** — Chrome, Edge, Firefox, Safari, and iOS Safari polish (`100dvh`, `scrollbar-width`/`scrollbar-color`, `16px` mobile inputs preventing iOS auto-zoom, `viewport-fit=cover` + `safe-area-inset-bottom`, `-webkit-backdrop-filter`, `prefers-reduced-motion`), native-feeling **5-tab mobile bottom navigation bar**, and larger TV/4K `:focus-visible` outlines.
- **Akhand Diya Companion & Habit Science** — Living brass diya SVG whose flame scales/glows with daily ritual %, plus optional **2-minute busy-day floor** (`microVersion`) and **habit stacking cue** (`stackTrigger`) backed by Alembic migration `a3c9e1f4b720`.
- **Public SEO Tools, Creator Profiles & Trust Pages** — Standalone `/quiz`, client-side `/tools/brahma-muhurta-calculator`, zero-login `/tools/pomodoro-tanpura`, privacy-safe `/u/:id` profiles, `/privacy`, `/terms`, `/changelog`, `robots.txt`, and `sitemap.xml`.
- **Portability, Badges & Optional Integrations** — GDPR full personal archive download (`GET /api/auth/export-all`), embeddable live GitHub README SVG streak badge (`GET /api/analytics/badge/<id>.svg`), Google Sign-In ID-token verification endpoint (`POST /api/auth/google`), optional `pywebpush` dispatcher (`push_service.py`), seamless Guest Mode → Account migration (`migration.js`), and PWA `shortcuts` + `share_target`.

### Fixed
- Replaced hardcoded Vercel invite URL in `ChallengesView.vue` with dynamic `window.location.origin`.
- Replaced `v-bind()` inside SVG `@keyframes` in `AkhandDiya.vue` with cross-browser SVG scale + `transform-box: fill-box` sway.

## [3.1.0] — 2026-12-28

### Added
- **Dhyana Sabha** silent co-focus rooms (`/app/rooms`), **Nada Ambient Soundscape Mixer** (Web Audio Tanpura, Brown Noise, Rain, Pad, Singing Bowl), 1-tap **Web Share API** & WhatsApp invites, zero-signup **Guest Mode** (`/guest`), **Magic Link** auth endpoints, **Web Push** `sw.js` scaffolding, adaptive *Swadhyaya* coach prompts, **Habit × Mood** correlation insights & **Year in Pixels** PNG poster, **Creator Blueprints** (`/b/:slug`), seasonal Vratas, palette skins (*Terracotta*, *Brass*, *Monsoon*), haptics, zero-cookie telemetry hook, and `docs/LAUNCH_KIT.md`.

## [3.0.0] — 2026-12-26

### Added
- Consumer Launch Edition: **Purushartha Balance Quiz** + 5m breath preview on `/`, **Smart Sankalp Decomposer** & AI Weekly Narrative (`ai.py`), **21/30/40/108-day Vrata Challenges** with PNG certificates, privacy-safe **Sangha Circles** with *Shubhkamna* nudges, **Voice-to-Swadhyaya**, **9:16 Sankalp Wrapped** story card, `.ics` calendar export, **Telegram Bot** webhook + docs, and loadable MV3 **New-Tab Extension** (`extensions/newtab/`).

## [2.2.0] — 2026-12-24

### Added
- **Full Account Lifecycle** — `Forgot Password` / `Reset Password` (hashed single-use `ActionToken` with optional Resend email delivery), email verification request/confirm flow, session invalidation across devices on password change (`token_version`), and password-confirmed self-serve account deletion (`DELETE /api/auth/me`).
- **Retention & Sharing** — 365-day Sadhana contribution heatmap (`GET /api/habits/heatmap` + `SadhanaHeatmap.vue`), configurable streak grace days (`0–2`), opt-in daily digest toggle (`digestEnabled`), shareable PNG achievement honor cards in Drishti Analytics, and read-only Sangha share links (`/share/:token`, `POST/DELETE /api/goals/:id/share`, zero PII exposed).
- **Power-User UX & PWA** — Installable web manifest (`manifest.webmanifest`), PNG icons (`192`/`512`), offline-ready service worker (`sw.js`), themed `NotFoundView` (404), global `Cmd/Ctrl+K` `CommandPalette`, drag-and-drop Kanban board transitions, and bulk JSON/CSV goal import (`POST /api/goals/import`).
- **Observability, Pagination & Testing** — `X-Request-ID` correlation headers, structured JSON access logs in production, optional Sentry SDK hook (`SENTRY_DSN`), backward-compatible `?page=&per_page=` pagination across goals/journal/users/admin goals/logs, automated `security-audit` CI job (`pip-audit` + `npm audit --omit=dev`), and Playwright E2E smoke test (`scripts/e2e_smoke.py`).

### Changed
- **Cold-Start & Render Free-Tier Resilience** — Raised Axios timeout to `60s` with a themed *"Waking up Sankalp server…"* banner and single GET retry; switched `render.yaml` Gunicorn to `--workers 1 --threads 4 --timeout 120` to unify `SimpleCache`/rate limits and cut memory usage.
- **Persistent Exports & Cleanup** — Stored async CSV exports in Postgres (`export_jobs.csv_content`) so downloads survive container restarts; deduplicated daily digest/overdue notifications (`dedupe_key`); eliminated N+1 queries in `execute_sadhana_digest()`; scheduled daily `purge_expired_tokens` cleanup in both Celery Beat and GitHub Actions.

## [2.1.0] — 2026-12-24

### Added
- **Alembic Database Migrations** (`backend/migrations/`) via `Flask-Migrate`, plus `psycopg[binary]` (v3 for SQLAlchemy 2.1) and `postgres://` URI normalization.
- **Server-Side JWT Logout Revocation** — `RevokedToken` table + cache-backed blocklist loader and `POST /api/auth/logout` wired into the Pinia auth store.
- **Frontend Tooling & Tests** — ESLint 10 flat config (`eslint-plugin-vue`), Vitest + `@vue/test-utils` + `happy-dom` unit test suite, and `npm ci` lockfile enforcement in CI/Docker.
- **Zero-Cost Cloud Deployment** — `render.yaml` Blueprint (pre-fork migrations & seeding, `SimpleCache`/sync fallback), hardened `vercel.json` headers, and free GitHub Actions cron workflow (`.github/workflows/scheduled-jobs.yml`) authenticated via constant-time `X-Cron-Secret`.

### Changed
- **Media Optimization** — Converted hero, auth courtyard, and mandala images from JPEG (`2.71 MB`) to WebP (`485 KB`, 82.1% smaller) with lazy/priority loading hints.
- **Nginx & Auth Hardening** — Enabled gzip, immutable asset caching, `no-cache` SPA entrypoint, and consistent security headers across all Nginx location blocks; `ENABLE_DEMO_LOGIN` now defaults to `false` in production and suspended demo accounts return `403`.
- **Docker & CI Reliability** — Added `backend/.dockerignore` and `frontend/.dockerignore`, fail-fast production secret checks, `IntegrityError`-safe pre-fork seeding, grouped Dependabot configs, and upgraded GitHub Actions to `v7` (Node 24 runtime) and Docker images (`node:26-alpine`, `nginx:1.31-alpine`).
- **Error Handling** — Attached `{ cause: err }` on re-thrown auth errors and skipped refresh interception on `/auth/demo-login` and `/auth/logout`; normalized trailing slashes on `VITE_API_URL`.

### Security
- Resolved all 21 `pip-audit` advisories (`Flask 3.1.3`, `Flask-CORS 6.0.5`, `Werkzeug 3.1.9`, `python-dotenv 1.2.4`, `pytest 9.2.0`) and the critical `happy-dom 21.0.4` advisory (`npm audit --omit=dev` reports 0 vulnerabilities).
- Upgraded `vite 8`, `@vitejs/plugin-vue 6`, `vitest 5`, `pinia 4`, `vue-router 5`, `eslint 10`, `globals 17`, `Flask-JWT-Extended 4.7.4`, `Flask-Caching 2.5.1`, and `psycopg[binary] 3.3.11` (with `prepare_threshold=None` for Neon PgBouncer pooling).

## [2.0.0] — 2026-12-23

### Added
- **Classical Indian Heritage UI** — Dual themes (**Royal Parchment** light & **Night Darbar** dark), `Cinzel`, `Cormorant Garamond`, `Noto Serif Devanagari`, and `Plus Jakarta Sans` typography, bespoke *jharokha*, lotus mandala, and gurukul courtyard illustrations.
- **Purushartha Framework** — Organize goals across *Dharma*, *Artha*, *Kama*, and *Moksha*.
- **Vue.js 3 Frontend** (`frontend/`) — Vite 6, Pinia state stores, Vue Router 4 with auth/admin RBAC guards, custom SVG charts, toast notifications, and confirmation modals.
- **Python Flask Backend** (`backend/`) — App factory pattern, SQLAlchemy ORM, Flask-JWT-Extended (access + refresh tokens), Flask-Limiter, Flask-Caching, and full REST API suite.
- **Redis & Celery Integration** — Auto-upgrades caching and task brokerage to Redis when reachable; Celery Worker & Beat scheduled jobs (`morning-sadhana-digest`, `overdue-goal-sweep`, `analytics-cache-refresh`) and async CSV exports with graceful standalone fallback.
- **Aspirant Modules** — Samiksha Dashboard, Sankalp Patra (Grid / List / Kanban + milestones + CSV/JSON/Celery exports + print view), Daily Sadhana 7-day habit tracker, Swadhyaya reflection journal, 8 curated Blueprints, Drishti analytics + Sanskrit badges, and Settings.
- **Admin Sabha Console** — Overview analytics, User RBAC (role & suspend management), global goal moderation, live *Subhashita* quote & blueprint curation, audit logs, and manual Celery job triggers.
- **DevOps & Quality** — `pytest` API suite, multi-stage Dockerfiles, `docker-compose.yml`, Nginx SPA config, GitHub Actions CI, Dependabot, and community health files.

### Removed
- Replaced legacy React/Firebase prototype stub files (including corrupted `GoalItem.js`).

## [1.1.0] — 2025-10-18

### Added
- Initial README documentation and SVG branding assets.

## [1.0.0] — 2025-09-15

### Added
- Initial React + Firebase prototype release.
