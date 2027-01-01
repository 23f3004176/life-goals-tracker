"""End-to-end Playwright smoke test verifying the built Vue 3 SPA against Flask.

Runs against an isolated temp SQLite database on 127.0.0.1:5055 using system Chrome
or Playwright's bundled Chromium.

Usage:
    python scripts/e2e_smoke.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND = os.path.join(ROOT, "backend")
PORT = 5055
BASE = f"http://127.0.0.1:{PORT}"


def wait_for_server(url: str, timeout: float = 20.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError(f"Server did not start at {url}")


def main():
    tmp_dir = tempfile.mkdtemp(prefix="sankalp_e2e_")
    db_path = os.path.join(tmp_dir, "e2e.db")
    env = os.environ.copy()
    env.update(
        {
            "FLASK_ENV": "development",
            "DATABASE_URL": f"sqlite:///{db_path}",
            "AUTO_CREATE_TABLES": "true",
            "AUTO_SEED": "true",
            "ENABLE_DEMO_LOGIN": "true",
            "USE_REDIS_CACHE": "false",
            "CACHE_TYPE": "SimpleCache",
            "PORT": str(PORT),
        }
    )

    py = os.path.join(BACKEND, ".venv", "bin", "python")
    if not os.path.exists(py):
        py = sys.executable

    proc = subprocess.Popen(
        [py, "run.py"],
        cwd=BACKEND,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    console_errors = []
    page_errors = []
    failed_responses = []

    try:
        wait_for_server(f"{BASE}/api/health")
        chrome_path = shutil.which("google-chrome") or shutil.which("chromium")
        with sync_playwright() as p:
            launch_kwargs = {"headless": True}
            if chrome_path:
                launch_kwargs["executable_path"] = chrome_path
            browser = p.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": 1280, "height": 860})
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text)
                if msg.type == "error"
                else None,
            )
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on(
                "response",
                lambda resp: failed_responses.append(f"{resp.status} {resp.request.method} {resp.url}")
                if resp.status >= 400
                else None,
            )

            # 1. Landing page, Purushartha Quiz (no login) & themed 404 route
            page.goto(f"{BASE}/", wait_until="networkidle")
            assert "Sankalp" in page.title()
            for _ in range(4):
                page.locator(".q-opt").nth(2).click()
            page.wait_for_selector(".quiz-result", timeout=5000)
            assert "Download 9:16 Story Card" in page.content()
            page.goto(f"{BASE}/this-route-does-not-exist", wait_until="networkidle")
            assert "Path Not Found" in page.content()
            print("[OK] Landing quiz (no login) & themed 404")

            # 2. Forgot password view & public SEO/trust routes reachable
            page.goto(f"{BASE}/forgot-password", wait_until="networkidle")
            assert "Reset Password" in page.content()
            page.goto(f"{BASE}/quiz", wait_until="networkidle")
            assert "Purushartha Balance Quiz" in page.content()
            page.goto(f"{BASE}/tools/brahma-muhurta-calculator", wait_until="networkidle")
            assert "Brahma Muhurta Calculator" in page.content()
            page.goto(f"{BASE}/tools/pomodoro-tanpura", wait_until="networkidle")
            assert "Pomodoro + Tanpura Studio" in page.content()
            page.goto(f"{BASE}/privacy", wait_until="networkidle")
            assert "Privacy Policy" in page.content()
            page.goto(f"{BASE}/security", wait_until="networkidle")
            assert "Security Practices" in page.content()
            page.goto(f"{BASE}/roadmap", wait_until="networkidle")
            assert "Public Roadmap" in page.content()
            page.goto(f"{BASE}/status", wait_until="networkidle")
            assert "System Status" in page.content()
            page.goto(f"{BASE}/blueprints", wait_until="networkidle")
            assert "Community Sankalp Blueprints" in page.content()
            page.goto(f"{BASE}/pricing", wait_until="networkidle")
            assert "Calm Pricing Built for Lifelong Discipline" in page.content()
            page.set_viewport_size({"width": 360, "height": 800})
            pr_overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            assert pr_overflow <= 4, f"Pricing mobile overflow: {pr_overflow}px"
            page.goto(f"{BASE}/gurukul", wait_until="networkidle")
            assert "Gurukul Cohorts &amp; Workspaces" in page.content() or "Gurukul Cohorts" in page.content()
            gk_overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            assert gk_overflow <= 4, f"Gurukul mobile overflow: {gk_overflow}px"
            page.set_viewport_size({"width": 1280, "height": 860})
            page.goto(f"{BASE}/api/docs", wait_until="networkidle")
            assert "Sankalp API Reference" in page.content()
            print("[OK] Forgot password, Quiz, SEO tools, Blueprints, Pricing, Gurukul, API Docs & Trust/Status pages")

            # 2b. Multi-viewport horizontal overflow check (mobile 360, tablet 768, TV 1920)
            for vw, vh, label in ((360, 800, "mobile"), (768, 1024, "tablet"), (1920, 1080, "TV")):
                page.set_viewport_size({"width": vw, "height": vh})
                page.goto(f"{BASE}/", wait_until="networkidle")
                overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert overflow <= 4, f"Horizontal overflow on {label} ({vw}x{vh}): {overflow}px"
            page.set_viewport_size({"width": 1280, "height": 860})
            print("[OK] Zero horizontal overflow across mobile, tablet, and TV viewports")

            # 3. Aspirant demo login -> Dashboard (Tapasya bar + Calm Focus toggle + ? shortcuts + Focus Timer)
            page.goto(f"{BASE}/login", wait_until="networkidle")
            page.get_by_role("button", name="Aspirant Demo").click()
            page.wait_for_url("**/app/dashboard", timeout=15000)
            page.wait_for_selector(".tapasya-bar", timeout=10000)
            dash_html = page.content()
            assert "XP" in dash_html
            assert "Today’s Sadhana Rituals" in dash_html
            assert "Flask API Live" not in dash_html
            assert "Redis + Celery Live" not in dash_html
            page.locator("#dashboard-calm-focus-toggle").click()
            assert page.locator("#dashboard-calm-focus-toggle").get_attribute("aria-checked") == "true"
            page.locator("#dashboard-calm-focus-toggle").click()
            # Desktop collapsible sidebar toggle (button + Ctrl+B + '[' shortcuts)
            sb_toggle = page.locator("#desktop-sidebar-toggle")
            sb = page.locator("#app-sidebar")
            sb_expanded_w = sb.evaluate("el => el.getBoundingClientRect().width")
            assert sb_expanded_w >= 250, f"Expected expanded sidebar >= 250px, got {sb_expanded_w}"
            sb_toggle.click()
            page.wait_for_timeout(320)
            assert sb_toggle.get_attribute("aria-expanded") == "false"
            assert "collapsed" in (sb.get_attribute("class") or "")
            sb_collapsed_w = sb.evaluate("el => el.getBoundingClientRect().width")
            assert sb_collapsed_w <= 90, f"Expected collapsed sidebar <= 90px, got {sb_collapsed_w}"
            page.keyboard.press("Control+b")
            page.wait_for_timeout(320)
            assert sb_toggle.get_attribute("aria-expanded") == "true"
            page.keyboard.press("[")
            page.wait_for_timeout(320)
            assert sb_toggle.get_attribute("aria-expanded") == "false"
            page.keyboard.press("[")
            page.wait_for_timeout(320)
            assert sb_toggle.get_attribute("aria-expanded") == "true"
            page.keyboard.press("Shift+?")
            page.get_by_role("dialog", name="Keyboard shortcuts").wait_for(timeout=5000)
            page.get_by_role("button", name="Close shortcuts guide").click()
            page.set_viewport_size({"width": 360, "height": 800})
            assert not sb_toggle.is_visible(), "Desktop sidebar toggle should be hidden on mobile"
            assert page.locator(".mobile-menu-btn").is_visible(), "Mobile menu button should be visible on mobile"
            dash_overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            assert dash_overflow <= 4, f"Dashboard mobile overflow: {dash_overflow}px"
            page.set_viewport_size({"width": 1280, "height": 860})
            page.get_by_role("button", name="Focus 25m").click()
            page.get_by_role("dialog", name="Dhyana Focus Timer").wait_for(timeout=5000)
            assert "25:00" in page.content()
            page.get_by_role("button", name="Close").click()
            page.get_by_role("button", name="App Preview Tour").click()
            page.get_by_role("dialog", name="Sankalp app preview tour").wait_for(timeout=5000)
            assert "Step 1 of 6" in page.content()
            page.get_by_role("button", name="Skip app tour").click()
            print("[OK] Aspirant demo login -> Dashboard cockpit, Sidebar toggle, Calm Focus, Shortcuts, Focus Timer & Tour")

            # 3a. Settings 5-tab sanctuary + mobile 360x800 overflow check
            page.goto(f"{BASE}/app/settings", wait_until="networkidle")
            assert page.locator('[role="tab"]').count() == 5
            page.get_by_role("tab", name="Atmosphere").click()
            assert "Heritage Color Palettes" in page.content()
            page.get_by_role("tab", name="Data & Security").click()
            assert "Data Sovereignty" in page.content()
            page.set_viewport_size({"width": 360, "height": 800})
            set_overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            assert set_overflow <= 4, f"Settings mobile overflow: {set_overflow}px"
            page.set_viewport_size({"width": 1280, "height": 860})
            print("[OK] Settings 5-sanctuary tabs & zero 360px mobile overflow")

            # 3b. Guest mode (no login) + Vrata Challenges & Sangha Circles + Dhyana Sabha Co-Focus Rooms
            ctx_guest = browser.new_context()
            pg = ctx_guest.new_page()
            pg.goto(f"{BASE}/guest", wait_until="networkidle")
            assert "Zero Signup" in pg.content()
            ctx_guest.close()
            print("[OK] Guest Mode local workspace (no login)")

            page.goto(f"{BASE}/app/challenges", wait_until="networkidle")
            page.wait_for_selector(".vrata-card", timeout=10000)
            assert "21-Day Brahma Muhurta" in page.content()
            page.get_by_role("button", name="Sangha Circles").click()
            assert "Create a Private Circle" in page.content()
            print("[OK] Vrata Challenges & Sangha Circles tabs")

            page.goto(f"{BASE}/app/rooms", wait_until="networkidle")
            page.wait_for_selector(".room-card", timeout=10000)
            assert "Brahma Muhurta Dawn" in page.content()
            print("[OK] Dhyana Sabha co-focus rooms")

            # 4. Cmd+K Command Palette opens & jumps to Sadhana
            page.keyboard.press("Control+k")
            page.get_by_placeholder("Jump to a page or run an action...").wait_for(
                timeout=5000
            )
            page.get_by_placeholder("Jump to a page or run an action...").fill("Sadhana")
            page.keyboard.press("Enter")
            page.wait_for_url("**/app/sadhana", timeout=10000)
            page.wait_for_selector(".hm-card", timeout=10000)
            assert "365-Day Sadhana Consistency" in page.content()
            print("[OK] Cmd+K palette -> Sadhana 365-day heatmap")

            # 5. Toggle first habit dot
            first_dot = page.locator(".habit-dot").first
            prev_pressed = first_dot.get_attribute("aria-pressed")
            first_dot.click()
            page.wait_for_timeout(400)
            assert first_dot.get_attribute("aria-pressed") != prev_pressed
            print("[OK] Habit toggle persisted")

            # 6. Goals page: create goal, Kanban view, enable share link -> view public page
            page.goto(f"{BASE}/app/goals", wait_until="networkidle")
            page.get_by_role("button", name="New Sankalp").click()
            page.locator("#goal-title").fill("E2E Heritage Goal")
            page.get_by_role("button", name="Create Sankalp").click()
            page.wait_for_timeout(600)
            assert "E2E Heritage Goal" in page.content()
            page.get_by_label("Kanban Board").click()
            page.wait_for_selector(".kanban-col", timeout=5000)
            page.locator(".kanban-card", has_text="E2E Heritage Goal").first.click()
            page.get_by_role("button", name="Enable Share Link").click()
            page.wait_for_timeout(500)
            share_val = page.locator(".drawer-panel input[readonly]").input_value()
            assert "/share/" in share_val
            print("[OK] Goal create, Kanban board & share link enabled")

            # 7. Visit read-only public share link in fresh context (no auth)
            ctx2 = browser.new_context()
            p2 = ctx2.new_page()
            p2.goto(share_val, wait_until="networkidle")
            assert "E2E Heritage Goal" in p2.content()
            assert "aarav@sankalp.in" not in p2.content()
            ctx2.close()
            print("[OK] Public Sangha share page (no PII leaked)")

            # 8. Logout & verify admin demo login -> Sabha Console
            page.get_by_role("button", name="Done", exact=True).click()
            page.get_by_role("button", name="Sign Out").click()
            page.wait_for_url("**/login", timeout=10000)
            page.get_by_role("button", name="Admin Sabha Demo").click()
            page.wait_for_url("**/app/admin", timeout=15000)
            assert "Sabha" in page.content()
            print("[OK] Logout & Admin Sabha RBAC login")

            browser.close()

        assert not page_errors, f"Page errors: {page_errors}"
        assert not console_errors, f"Console errors: {console_errors} | HTTP>=400: {failed_responses}"
        print("\nALL E2E CHECKS PASSED WITH 0 CONSOLE / PAGE ERRORS!")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
