import pytest
from app import create_app
from app.extensions import db
from app.seed import seed_database


@pytest.fixture()
def client():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        seed_database()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def _login(client, email, password):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    token = resp.get_json()["accessToken"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.get_json()
    assert body["status"] == "ok"
    assert "Flask" in body["stack"]["backend"]
    assert "Vue" in body["stack"]["frontend"]


def test_public_quotes_and_templates(client):
    q = client.get("/api/quotes")
    assert q.status_code == 200
    assert len(q.get_json()["quotes"]) >= 5

    t = client.get("/api/templates")
    assert t.status_code == 200
    assert len(t.get_json()["templates"]) >= 5


def test_register_and_goal_lifecycle(client):
    reg = client.post(
        "/api/auth/register",
        json={"name": "Kavya Rao", "email": "kavya@test.in", "password": "Password123"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.get_json()['accessToken']}"}

    # Create goal with two milestones
    create = client.post(
        "/api/goals",
        headers=headers,
        json={
            "title": "Learn Sanskrit Basics",
            "pillar": "moksha",
            "category": "education",
            "priority": "high",
            "milestones": [{"title": "Learn Devanagari script"}, {"title": "Read 10 shlokas"}],
        },
    )
    assert create.status_code == 201
    goal = create.get_json()["goal"]
    assert goal["progress"] == 0
    assert len(goal["milestones"]) == 2

    # Toggle first milestone -> progress auto-updates to 50%
    ms1_id = goal["milestones"][0]["id"]
    ms2_id = goal["milestones"][1]["id"]
    tog1 = client.patch(f"/api/goals/{goal['id']}/milestones/{ms1_id}", headers=headers, json={"completed": True})
    assert tog1.status_code == 200
    assert tog1.get_json()["goal"]["progress"] == 50
    assert tog1.get_json()["goal"]["status"] == "in_progress"

    # Toggle second milestone -> 100% completed
    tog2 = client.patch(f"/api/goals/{goal['id']}/milestones/{ms2_id}", headers=headers, json={"completed": True})
    assert tog2.get_json()["goal"]["progress"] == 100
    assert tog2.get_json()["goal"]["status"] == "completed"

    # Async Celery export (eager mode)
    exp = client.post("/api/goals/export/async", headers=headers)
    assert exp.status_code == 202
    job = exp.get_json()["job"]
    assert job["status"] == "completed"
    assert job["rowsCount"] == 1

    # Download CSV
    dl = client.get(f"/api/goals/export/jobs/{job['id']}/download", headers=headers)
    assert dl.status_code == 200
    assert b"Learn Sanskrit Basics" in dl.data

    # Delete goal
    d = client.delete(f"/api/goals/{goal['id']}", headers=headers)
    assert d.status_code == 200


def test_rbac_blocks_aspirant_from_admin(client):
    user_headers = _login(client, "aarav@sankalp.in", "Aspirant@123")
    res = client.get("/api/admin/overview", headers=user_headers)
    assert res.status_code == 403

    admin_headers = _login(client, "admin@sankalp.in", "Admin@123")
    ok = client.get("/api/admin/overview", headers=admin_headers)
    assert ok.status_code == 200
    assert ok.get_json()["metrics"]["totalUsers"] >= 4


def test_habits_journal_and_analytics(client):
    headers = _login(client, "aarav@sankalp.in", "Aspirant@123")

    h = client.post("/api/habits", headers=headers, json={"title": "Evening Walk", "pillar": "kama"})
    assert h.status_code == 201
    hid = h.get_json()["habit"]["id"]

    t = client.post(f"/api/habits/{hid}/toggle", headers=headers, json={})
    assert t.status_code == 200
    assert t.get_json()["habit"]["streak"] >= 1

    j = client.post(
        "/api/journal",
        headers=headers,
        json={"title": "Calm evening", "mood": "calm", "gratitude": "Family & health"},
    )
    assert j.status_code == 201

    an = client.get("/api/analytics/me", headers=headers)
    assert an.status_code == 200
    assert "pillarStats" in an.get_json()
    assert len(an.get_json()["badges"]) >= 5


def test_admin_can_trigger_celery_jobs_and_manage_quotes(client):
    admin_headers = _login(client, "admin@sankalp.in", "Admin@123")
    job = client.post("/api/admin/jobs/run/overdue_sweep", headers=admin_headers)
    assert job.status_code == 200

    q = client.post(
        "/api/admin/quotes",
        headers=admin_headers,
        json={"sanskrit": "सत्यमेव जयते", "meaning": "Truth alone triumphs", "source": "Mundaka Upanishad"},
    )
    assert q.status_code == 201

    tpl = client.post(
        "/api/admin/templates",
        headers=admin_headers,
        json={
            "title": "30-Day Sanskrit Shloka Study",
            "pillar": "moksha",
            "category": "spiritual",
            "durationDays": 30,
            "milestones": ["Learn 10 verses", "Write commentary"],
        },
    )
    assert tpl.status_code == 201
    tpl_id = tpl.get_json()["template"]["id"]

    listed = client.get("/api/admin/templates", headers=admin_headers)
    assert listed.status_code == 200
    assert any(t["id"] == tpl_id for t in listed.get_json()["templates"])

    deleted = client.delete(f"/api/admin/templates/{tpl_id}", headers=admin_headers)
    assert deleted.status_code == 200


def test_validation_csv_sanitization_and_idor_guards(client):
    user_headers = _login(client, "aarav@sankalp.in", "Aspirant@123")
    admin_headers = _login(client, "admin@sankalp.in", "Admin@123")

    # Invalid registration email rejected
    bad_reg = client.post(
        "/api/auth/register",
        json={"name": "Test User", "email": "not-an-email", "password": "Password123"},
    )
    assert bad_reg.status_code == 400

    # Invalid goal progress and targetDate return 400 cleanly instead of 500
    bad_prog = client.post(
        "/api/goals",
        headers=user_headers,
        json={"title": "Test", "progress": "invalid"},
    )
    assert bad_prog.status_code == 400

    bad_date = client.post(
        "/api/goals",
        headers=user_headers,
        json={"title": "Test", "targetDate": "not-a-date"},
    )
    assert bad_date.status_code == 400

    # CSV formula injection sanitization
    formula_goal = client.post(
        "/api/goals",
        headers=user_headers,
        json={"title": "=CMD|' /C calc'!A0", "tags": "+SUM(1,2)"},
    )
    assert formula_goal.status_code == 201
    gid = formula_goal.get_json()["goal"]["id"]

    csv_resp = client.get("/api/goals/export/csv", headers=user_headers)
    assert csv_resp.status_code == 200
    assert b"'=CMD" in csv_resp.data
    assert b"'+SUM" in csv_resp.data

    # Journal linking works for own goal and unlinks cleanly when goal is deleted
    j_ok = client.post(
        "/api/journal",
        headers=user_headers,
        json={"title": "Linked reflection", "mood": "calm", "goalId": gid},
    )
    assert j_ok.status_code == 201
    assert j_ok.get_json()["entry"]["goalTitle"] == "=CMD|' /C calc'!A0"

    # Admin creates a private goal; user cannot link journal to admin's goal (IDOR guard)
    admin_goal = client.post(
        "/api/goals",
        headers=admin_headers,
        json={"title": "Admin Private Goal"},
    )
    assert admin_goal.status_code == 201
    admin_gid = admin_goal.get_json()["goal"]["id"]

    j_idor = client.post(
        "/api/journal",
        headers=user_headers,
        json={"title": "Cross-user attempt", "goalId": admin_gid},
    )
    assert j_idor.status_code == 400

    # Deleting goal linked from journal leaves journal intact with goalId=None
    del_goal = client.delete(f"/api/goals/{gid}", headers=user_headers)
    assert del_goal.status_code == 200
    j_list = client.get("/api/journal", headers=user_headers)
    matched = [e for e in j_list.get_json()["entries"] if e["id"] == j_ok.get_json()["entry"]["id"]]
    assert matched and matched[0]["goalId"] is None


def test_habit_update_date_validation_and_milestone_completion_sync(client):
    headers = _login(client, "aarav@sankalp.in", "Aspirant@123")

    # Habit update & invalid toggle date
    h = client.post("/api/habits", headers=headers, json={"title": "Pranayama", "targetPerWeek": 5})
    assert h.status_code == 201
    hid = h.get_json()["habit"]["id"]

    upd = client.put(f"/api/habits/{hid}", headers=headers, json={"title": "Nadi Shodhana", "targetPerWeek": 6})
    assert upd.status_code == 200
    assert upd.get_json()["habit"]["title"] == "Nadi Shodhana"
    assert upd.get_json()["habit"]["targetPerWeek"] == 6

    bad_toggle = client.post(f"/api/habits/{hid}/toggle", headers=headers, json={"date": "bad-date"})
    assert bad_toggle.status_code == 400

    # Completing a goal via PUT syncs its milestones to completed=True
    g = client.post(
        "/api/goals",
        headers=headers,
        json={
            "title": "Finish Milestone Sync",
            "milestones": [{"title": "Step 1"}, {"title": "Step 2"}],
        },
    )
    assert g.status_code == 201
    gid = g.get_json()["goal"]["id"]

    done = client.put(f"/api/goals/{gid}", headers=headers, json={"status": "completed", "progress": 100})
    assert done.status_code == 200
    assert all(m["completed"] for m in done.get_json()["goal"]["milestones"])


def test_jwt_logout_revocation_and_demo_suspension_guard(client):
    login = client.post("/api/auth/login", json={"email": "aarav@sankalp.in", "password": "Aspirant@123"})
    assert login.status_code == 200
    access = login.get_json()["accessToken"]
    refresh = login.get_json()["refreshToken"]
    headers = {"Authorization": f"Bearer {access}"}

    # Token works before logout
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    # Logout revokes both access and refresh tokens
    out = client.post("/api/auth/logout", headers=headers, json={"refreshToken": refresh})
    assert out.status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert client.post("/api/auth/refresh", headers={"Authorization": f"Bearer {refresh}"}).status_code == 401

    # Suspending demo user prevents demo-login from auto-unsuspending them
    admin_headers = _login(client, "admin@sankalp.in", "Admin@123")
    users = client.get("/api/admin/users", headers=admin_headers).get_json()["users"]
    aarav = next(u for u in users if u["email"] == "aarav@sankalp.in")
    susp = client.patch(f"/api/admin/users/{aarav['id']}", headers=admin_headers, json={"status": "suspended"})
    assert susp.status_code == 200

    blocked_demo = client.post("/api/auth/demo-login", json={"role": "user"})
    assert blocked_demo.status_code == 403


def test_production_secret_guard_cron_secret_and_postgres_uri(monkeypatch):
    from app.config import _database_uri

    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@host:5432/db")
    normalized = _database_uri()
    assert normalized == "postgresql://user:pass@host:5432/db"
    import sqlalchemy as sa
    pg_engine = sa.create_engine(normalized, connect_args={"prepare_threshold": None})
    assert pg_engine.dialect.name == "postgresql"
    assert pg_engine.dialect.driver == "psycopg"
    pg_engine.dispose()

    # Production refuses default secrets
    monkeypatch.setenv("SECRET_KEY", "change-this-secret-in-production")
    monkeypatch.setenv("JWT_SECRET_KEY", "change-this-jwt-secret-in-production")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")

    # X-Cron-Secret authorizes scheduled jobs cleanly
    app = create_app("testing")
    app.config["CRON_JOB_SECRET"] = "test-cron-secret-value"
    with app.app_context():
        db.create_all()
        seed_database()
        tc = app.test_client()
        assert tc.post("/api/admin/jobs/run/overdue_sweep").status_code == 401
        assert tc.post(
            "/api/admin/jobs/run/overdue_sweep",
            headers={"X-Cron-Secret": "wrong-secret"},
        ).status_code == 401
        ok = tc.post(
            "/api/admin/jobs/run/overdue_sweep",
            headers={"X-Cron-Secret": "test-cron-secret-value"},
        )
        assert ok.status_code == 200
        db.session.remove()
        db.drop_all()


def test_reliability_pagination_exports_dedupe_and_token_cleanup(client):
    headers = _login(client, "aarav@sankalp.in", "Aspirant@123")
    admin_headers = _login(client, "admin@sankalp.in", "Admin@123")

    # Request ID header echoed
    h_resp = client.get("/api/health", headers={"X-Request-ID": "req-test-123"})
    assert h_resp.headers.get("X-Request-ID") == "req-test-123"

    # Server-side pagination on goals & logs
    paged = client.get("/api/goals?page=1&per_page=2", headers=headers)
    assert paged.status_code == 200
    assert len(paged.get_json()["goals"]) == 2
    assert paged.get_json()["pagination"]["total"] >= 4
    assert paged.get_json()["pagination"]["hasNext"] is True

    logs_p = client.get("/api/admin/logs?page=1&per_page=3", headers=admin_headers)
    assert logs_p.status_code == 200
    assert len(logs_p.get_json()["logs"]) <= 3
    assert "pagination" in logs_p.get_json()

    # Persistent CSV export stored in DB (survives disk wipe)
    exp = client.post("/api/goals/export/async", headers=headers)
    assert exp.status_code == 202
    job_id = exp.get_json()["job"]["id"]
    with client.application.app_context():
        from app.models import ExportJob

        j = db.session.get(ExportJob, job_id)
        assert j.csv_content and "Title" in j.csv_content
        j.file_path = None
        db.session.commit()
    dl = client.get(f"/api/goals/export/jobs/{job_id}/download", headers=headers)
    assert dl.status_code == 200
    assert b"Launch Open-Source Heritage" in dl.data

    # Daily digest notification deduplication
    first = client.post("/api/admin/jobs/run/sadhana_digest", headers=admin_headers).get_json()["result"]
    second = client.post("/api/admin/jobs/run/sadhana_digest", headers=admin_headers).get_json()["result"]
    assert first["digestsSent"] >= 1
    assert second["digestsSent"] == 0

    # Expired token cleanup task works
    with client.application.app_context():
        from datetime import timedelta
        from app.models import RevokedToken, utcnow

        db.session.add(
            RevokedToken(
                jti="expired-test-jti",
                token_type="access",
                expires_at=utcnow() - timedelta(days=2),
            )
        )
        db.session.commit()
    purge = client.post("/api/admin/jobs/run/purge_expired_tokens", headers=admin_headers)
    assert purge.status_code == 200
    assert purge.get_json()["result"]["revokedTokensPurged"] >= 1


def test_auth_lifecycle_import_share_heatmap_and_grace_streak(client):
    from datetime import date, timedelta
    from app.models import ActionToken, Habit, HabitLog, User
    from app.routes.auth import _hash_token

    # Register fresh user
    reg = client.post(
        "/api/auth/register",
        json={"name": "Kavya Rao", "email": "kavya@test.local", "password": "Password@1"},
    )
    assert reg.status_code == 201
    old_access = reg.get_json()["accessToken"]
    old_headers = {"Authorization": f"Bearer {old_access}"}
    assert reg.get_json()["user"]["emailVerified"] is False

    # Change password revokes old session & issues fresh valid tokens
    pw = client.put(
        "/api/auth/password",
        headers=old_headers,
        json={"currentPassword": "Password@1", "newPassword": "Password@2"},
    )
    assert pw.status_code == 200
    assert client.get("/api/auth/me", headers=old_headers).status_code == 401
    new_headers = {"Authorization": f"Bearer {pw.get_json()['accessToken']}"}
    assert client.get("/api/auth/me", headers=new_headers).status_code == 200

    # Forgot/reset password flow via single-use hashed ActionToken
    fp = client.post("/api/auth/forgot-password", json={"email": "kavya@test.local"})
    assert fp.status_code == 200
    with client.application.app_context():
        raw_reset = "unit-test-reset-token-123456"
        u = User.query.filter_by(email="kavya@test.local").first()
        from app.models import utcnow

        db.session.add(
            ActionToken(
                user_id=u.id,
                token_hash=_hash_token(raw_reset),
                purpose="password_reset",
                expires_at=utcnow() + timedelta(minutes=30),
            )
        )
        db.session.commit()
    rp = client.post("/api/auth/reset-password", json={"token": raw_reset, "newPassword": "Password@3"})
    assert rp.status_code == 200
    # Reusing same token fails
    assert client.post("/api/auth/reset-password", json={"token": raw_reset, "newPassword": "Password@4"}).status_code == 400
    # Old token invalidated after reset
    assert client.get("/api/auth/me", headers=new_headers).status_code == 401

    login3 = client.post("/api/auth/login", json={"email": "kavya@test.local", "password": "Password@3"})
    assert login3.status_code == 200
    h3 = {"Authorization": f"Bearer {login3.get_json()['accessToken']}"}

    # Bulk JSON import
    imp = client.post(
        "/api/goals/import",
        headers=h3,
        json={"goals": [{"title": "Imported Sankalp", "pillar": "artha", "milestones": ["M1", "M2"]}]},
    )
    assert imp.status_code == 201
    assert imp.get_json()["importedCount"] == 1
    gid = client.get("/api/goals", headers=h3).get_json()["goals"][0]["id"]

    # Public read-only Sangha share link (no email exposed)
    sh = client.post(f"/api/goals/{gid}/share", headers=h3)
    assert sh.status_code == 200
    token = sh.get_json()["shareToken"]
    pub = client.get(f"/api/public/goals/{token}")
    assert pub.status_code == 200
    assert pub.get_json()["goal"]["title"] == "Imported Sankalp"
    assert "ownerEmail" not in pub.get_json()["goal"]
    assert client.delete(f"/api/goals/{gid}/share", headers=h3).status_code == 200
    assert client.get(f"/api/public/goals/{token}").status_code == 404

    # 365-day heatmap & 1-day grace streak
    h_create = client.post("/api/habits", headers=h3, json={"title": "Dhyana", "graceDaysPerWeek": 1})
    hid = h_create.get_json()["habit"]["id"]
    today = date.today()
    with client.application.app_context():
        # Completed today & 2 days ago (1 missed day bridged by grace day!)
        db.session.add(HabitLog(habit_id=hid, log_date=today.isoformat(), completed=True))
        db.session.add(HabitLog(habit_id=hid, log_date=(today - timedelta(days=2)).isoformat(), completed=True))
        db.session.commit()
        h_obj = db.session.get(Habit, hid)
        assert h_obj.calculate_streak() == 2

    hm = client.get("/api/habits/heatmap", headers=h3)
    assert hm.status_code == 200
    assert len(hm.get_json()["days"]) == 365
    assert hm.get_json()["totalCheckins"] == 2

    # Self-serve account deletion (wrong password rejected, right password deletes cleanly)
    assert client.delete("/api/auth/me", headers=h3, json={"password": "wrong"}).status_code == 400
    assert client.delete("/api/auth/me", headers=h3, json={"password": "Password@3"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "kavya@test.local", "password": "Password@3"}).status_code == 401


def test_csv_formula_roundtrip_and_digest_windows(client):
    import io
    from app.validators import sanitize_csv_cell, unescape_csv_cell
    from app.tasks import execute_sadhana_digest
    from app.models import User, Goal

    # 1. Pure helper symmetry
    assert sanitize_csv_cell("=SUM(A1)") == "'=SUM(A1)"
    assert unescape_csv_cell("'=SUM(A1)") == "=SUM(A1)"
    assert unescape_csv_cell("'+1+1") == "+1+1"
    assert unescape_csv_cell("'-danger") == "-danger"
    assert unescape_csv_cell("'@cmd") == "@cmd"
    # Genuine leading apostrophe before normal text is preserved verbatim
    assert unescape_csv_cell("'Arjuna's pledge") == "'Arjuna's pledge"

    # 2. HTTP CSV export -> import round-trip
    reg = client.post(
        "/api/auth/register",
        json={"name": "CSV Tester", "email": "csv@test.local", "password": "Password@1"},
    )
    h = {"Authorization": f"Bearer {reg.get_json()['accessToken']}"}
    c = client.post("/api/goals", headers=h, json={"title": "=Formula Title", "pillar": "dharma"})
    assert c.status_code == 201
    exported = client.get("/api/goals/export/csv", headers=h)
    assert exported.status_code == 200
    csv_bytes = exported.data
    assert b"'=Formula Title" in csv_bytes

    imp = client.post(
        "/api/goals/import",
        headers=h,
        data={"file": (io.BytesIO(csv_bytes), "goals.csv")},
        content_type="multipart/form-data",
    )
    assert imp.status_code == 201
    titles = [g["title"] for g in client.get("/api/goals", headers=h).get_json()["goals"]]
    assert titles.count("=Formula Title") == 2

    # 3. Digest window matching (morning vs evening) + daily deduplication
    from datetime import date
    from app.models import Notification

    with client.application.app_context():
        u = User.query.filter_by(email="csv@test.local").first()
        u.daily_focus_time = "07:00 PM (Evening Quiet)"
        db.session.commit()
        digest_key = f"digest:{date.today().isoformat()}"

        # Morning pass skips evening user
        morning = execute_sadhana_digest(window="morning")
        assert morning["window"] == "morning"
        assert (
            Notification.query.filter_by(user_id=u.id, dedupe_key=digest_key).count() == 0
        )

        # Evening pass delivers to evening user
        evening = execute_sadhana_digest(window="evening")
        assert evening["window"] == "evening"
        assert (
            Notification.query.filter_by(user_id=u.id, dedupe_key=digest_key).count() == 1
        )

        # Re-running all-windows pass same day deduplicates cleanly
        execute_sadhana_digest()
        assert (
            Notification.query.filter_by(user_id=u.id, dedupe_key=digest_key).count() == 1
        )
        assert Goal.query.filter_by(user_id=u.id).count() == 2


def test_tapasya_xp_daily_pulse_and_insights(client):
    from datetime import date, timedelta
    from app.models import Habit, HabitLog

    reg = client.post(
        "/api/auth/register",
        json={"name": "Tapasvi Test", "email": "tapasya@test.local", "password": "Password@1"},
    )
    h = {"Authorization": f"Bearer {reg.get_json()['accessToken']}"}

    # Create a goal with 2 milestones, complete 1 so Zeigarnik nextMilestone surfaces the last step
    g_res = client.post(
        "/api/goals",
        headers=h,
        json={"title": "Master Sanskrit", "pillar": "dharma", "milestones": ["Step 1", "Step 2"]},
    )
    gid = g_res.get_json()["goal"]["id"]
    ms_list = g_res.get_json()["goal"]["milestones"]
    client.patch(f"/api/goals/{gid}/milestones/{ms_list[0]['id']}", headers=h, json={"completed": True})

    # Create a habit with a 3-day streak ending yesterday (at-risk today!)
    hab = client.post("/api/habits", headers=h, json={"title": "Pranayama", "pillar": "moksha"})
    hid = hab.get_json()["habit"]["id"]
    today = date.today()
    with client.application.app_context():
        for d in (1, 2, 3):
            db.session.add(HabitLog(habit_id=hid, log_date=(today - timedelta(days=d)).isoformat(), completed=True))
        db.session.commit()

    an = client.get("/api/analytics/me", headers=h)
    assert an.status_code == 200
    data = an.get_json()

    assert data["tapasya"]["xp"] == 25 + 30 + 15  # 1 milestone (25) + 3 checkins (30) + bestStreak 3*5 (15)
    assert data["tapasya"]["level"] == 1
    assert data["dailyPulse"]["atRiskCount"] == 1
    assert data["dailyPulse"]["allDoneToday"] is False
    assert data["dailyPulse"]["journaledToday"] is False
    assert data["nextMilestone"]["goalTitle"] == "Master Sanskrit"
    assert data["nextMilestone"]["milestoneTitle"] == "Step 2"
    assert data["nextMilestone"]["remainingCount"] == 1
    assert data["nextBadge"] is not None
    assert any("Protect 1 active streak" in i["title"] for i in data["insights"])
    assert any("1 step left" in i["title"] for i in data["insights"])

    # Log today's habit & a quick reflection -> streak protected, journaledToday becomes True
    assert client.post(f"/api/habits/{hid}/toggle", headers=h, json={"date": today.isoformat()}).status_code == 200
    assert (
        client.post(
            "/api/journal",
            headers=h,
            json={"title": "Morning win", "entryDate": today.isoformat(), "mood": "grateful", "gratitude": "Calm breath"},
        ).status_code
        == 201
    )
    an2 = client.get("/api/analytics/me", headers=h).get_json()
    assert an2["dailyPulse"]["allDoneToday"] is True
    assert an2["dailyPulse"]["atRiskCount"] == 0
    assert an2["dailyPulse"]["journaledToday"] is True
    assert an2["tapasya"]["xp"] == 25 + 40 + 20 + 20  # +1 checkin (10), +1 streak day (5), +1 journal (20)


def test_v230_timezone_focus_habit_goal_and_weekly_review(client):
    reg1 = client.post(
        "/api/auth/register",
        json={"name": "Rhea IST", "email": "rhea@test.local", "password": "Password@1"},
    )
    h1 = {"Authorization": f"Bearer {reg1.get_json()['accessToken']}"}
    assert reg1.get_json()["user"]["timezone"] == "Asia/Kolkata"

    # Reject invalid timezone, accept valid IANA timezone
    assert client.put("/api/auth/profile", headers=h1, json={"timezone": "Mars/Olympus"}).status_code == 400
    upd_tz = client.put("/api/auth/profile", headers=h1, json={"timezone": "Asia/Kolkata"})
    assert upd_tz.status_code == 200
    assert upd_tz.get_json()["user"]["timezone"] == "Asia/Kolkata"

    # Create goal & second user to verify IDOR protection on Habit.goalId and FocusSession.goalId
    g1 = client.post("/api/goals", headers=h1, json={"title": "Ship Backend API", "pillar": "artha", "priority": "high"})
    gid1 = g1.get_json()["goal"]["id"]

    reg2 = client.post(
        "/api/auth/register",
        json={"name": "Other User", "email": "other23@test.local", "password": "Password@2"},
    )
    h2 = {"Authorization": f"Bearer {reg2.get_json()['accessToken']}"}
    assert client.post("/api/habits", headers=h2, json={"title": "Steal", "goalId": gid1}).status_code == 400
    assert client.post("/api/focus/sessions", headers=h2, json={"durationMinutes": 25, "goalId": gid1}).status_code == 404

    # Link habit to own goal
    hab = client.post("/api/habits", headers=h1, json={"title": "45m Coding", "pillar": "artha", "goalId": gid1})
    assert hab.status_code == 201
    assert hab.get_json()["habit"]["goalId"] == gid1
    assert hab.get_json()["habit"]["goalTitle"] == "Ship Backend API"
    hid1 = hab.get_json()["habit"]["id"]

    # Log persistent focus session (+15 XP)
    fs = client.post(
        "/api/focus/sessions",
        headers=h1,
        json={"durationMinutes": 25, "goalId": gid1, "habitId": hid1, "label": "Deep API Build"},
    )
    assert fs.status_code == 201
    summary = client.get("/api/focus/sessions", headers=h1).get_json()["summary"]
    assert summary["totalSessions"] == 1
    assert summary["todayMinutes"] == 25
    assert summary["monthMinutes"] == 25

    # Analytics includes focus XP & full rank tier ladder
    an = client.get("/api/analytics/me", headers=h1).get_json()
    assert an["tapasya"]["xp"] == 15
    assert len(an["tapasya"]["tiers"]) == 6
    assert an["focusStats"]["totalMinutes"] == 25
    assert an["summary"]["focusSessionsCount"] == 1

    # Complete a goal and verify Weekly Samiksha review counts it without error
    g_done = client.post("/api/goals", headers=h1, json={"title": "Finish Book", "pillar": "moksha"})
    assert client.put(f"/api/goals/{g_done.get_json()['goal']['id']}", headers=h1, json={"status": "completed", "progress": 100}).status_code == 200

    # Weekly Samiksha review endpoint
    wr = client.get("/api/analytics/weekly-review", headers=h1)
    assert wr.status_code == 200
    wdata = wr.get_json()
    assert wdata["goalsCompleted"] == 1
    assert wdata["focusMinutes"] == 25
    assert wdata["focusSessions"] == 1
    assert wdata["topFocusGoals"][0]["title"] == "Ship Backend API"
    assert wdata["neglectedPillar"] in ("dharma", "kama")

    # Deleting goal safely nullifies Habit.goal_id and FocusSession.goal_id
    assert client.delete(f"/api/goals/{gid1}", headers=h1).status_code == 200
    habits_after = client.get("/api/habits", headers=h1).get_json()["habits"]
    assert habits_after[0]["goalId"] is None
    assert habits_after[0]["goalTitle"] is None
    sessions_after = client.get("/api/focus/sessions", headers=h1).get_json()["sessions"]
    assert sessions_after[0]["goalId"] is None


def test_v300_ai_challenges_sangha_calendar_telegram(client):
    from app.seed import ensure_default_challenges

    with client.application.app_context():
        ensure_default_challenges()

    reg1 = client.post(
        "/api/auth/register",
        json={"name": "Kavya One", "email": "kavya@test.local", "password": "Password@1"},
    )
    h1 = {"Authorization": f"Bearer {reg1.get_json()['accessToken']}"}

    reg2 = client.post(
        "/api/auth/register",
        json={"name": "Vikram Two", "email": "vikram@test.local", "password": "Password@2"},
    )
    h2 = {"Authorization": f"Bearer {reg2.get_json()['accessToken']}"}
    u2_id = reg2.get_json()["user"]["id"]

    # 1. AI decompose (deterministic domain fallback when GEMINI_API_KEY unset)
    dec_bad = client.post("/api/ai/decompose", headers=h1, json={"prompt": "hi"})
    assert dec_bad.status_code == 400
    dec = client.post(
        "/api/ai/decompose",
        headers=h1,
        json={"prompt": "Train calmly for a half marathon", "durationDays": 90},
    )
    assert dec.status_code == 200
    plan = dec.get_json()["plan"]
    assert dec.get_json()["source"] == "local"
    assert plan["pillar"] == "kama"
    assert plan["category"] == "health"
    assert len(plan["milestones"]) == 5
    assert len(plan["habits"]) == 2

    # 2. Vrata Challenges: public list -> join creates linked habit -> leave preserves habit
    pub_ch = client.get("/api/challenges")
    assert pub_ch.status_code == 200
    challenges = pub_ch.get_json()["challenges"]
    assert len(challenges) >= 7
    slug = "brahma-muhurta-21"

    join_res = client.post(f"/api/challenges/{slug}/join", headers=h1)
    assert join_res.status_code == 201
    habit_id = join_res.get_json()["habitId"]
    assert habit_id is not None

    # Idempotent second join returns 200
    assert client.post(f"/api/challenges/{slug}/join", headers=h1).status_code == 200

    # Log linked habit today (in default user timezone Asia/Kolkata) and verify progress
    from app.auth_utils import user_today

    today_iso = user_today().isoformat()
    assert client.post(f"/api/habits/{habit_id}/toggle", headers=h1, json={"date": today_iso}).status_code == 200
    my_ch = client.get("/api/challenges", headers=h1).get_json()["challenges"]
    joined_row = next(c for c in my_ch if c["slug"] == slug)
    assert joined_row["joined"] is True
    assert joined_row["completedDays"] == 1
    assert joined_row["completedToday"] is True
    assert joined_row["participantsCount"] == 1

    # Private goal & journal for Kavya (must NOT leak in Sangha)
    client.post("/api/goals", headers=h1, json={"title": "SUPER SECRET GOAL", "pillar": "artha"})
    client.post("/api/journal", headers=h1, json={"title": "PRIVATE DIARY", "wins": "Secret diary line"})

    # 3. Sangha Circles: create -> join -> privacy check -> nudge dedupe -> leave
    cc = client.post("/api/sangha/circles", headers=h1, json={"name": "Dawn Readers"})
    assert cc.status_code == 201
    circle = cc.get_json()["circle"]
    code = circle["inviteCode"]
    cid = circle["id"]
    assert len(code) == 8

    jc = client.post("/api/sangha/join", headers=h2, json={"inviteCode": code.lower()})
    assert jc.status_code == 200
    payload_str = jc.get_data(as_text=True)
    assert "SUPER SECRET GOAL" not in payload_str
    assert "PRIVATE DIARY" not in payload_str
    assert "kavya@test.local" not in payload_str
    assert len(jc.get_json()["circle"]["members"]) == 2

    nudge1 = client.post(f"/api/sangha/circles/{cid}/nudge/{u2_id}", headers=h1)
    assert nudge1.status_code == 200
    assert "Shubhkamna sent" in nudge1.get_json()["message"]
    nudge2 = client.post(f"/api/sangha/circles/{cid}/nudge/{u2_id}", headers=h1)
    assert "already sent" in nudge2.get_json()["message"]

    # 4. AI Weekly Narrative
    narr = client.get("/api/ai/weekly-narrative", headers=h1)
    assert narr.status_code == 200
    assert len(narr.get_json()["narrative"]) > 30
    assert narr.get_json()["stats"]["checkins7d"] >= 1

    # 5. Calendar .ics export
    ics_res = client.get("/api/calendar/sankalp.ics", headers=h1)
    assert ics_res.status_code == 200
    assert "text/calendar" in ics_res.content_type
    ics_text = ics_res.get_data(as_text=True)
    assert "BEGIN:VCALENDAR" in ics_text
    assert "RRULE:FREQ=DAILY" in ics_text

    # 6. Telegram webhook: 503 when secret unset, 401 on wrong secret, full flow when valid
    assert client.post("/api/integrations/telegram/webhook", json={}).status_code == 503
    client.application.config["TELEGRAM_WEBHOOK_SECRET"] = "test-tg-secret"
    assert (
        client.post(
            "/api/integrations/telegram/webhook",
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"},
            json={},
        ).status_code
        == 401
    )

    lc = client.post("/api/integrations/telegram/link-code", headers=h1)
    assert lc.status_code == 200
    link_code = lc.get_json()["linkCode"]

    tg_headers = {"X-Telegram-Bot-Api-Secret-Token": "test-tg-secret"}
    start_res = client.post(
        "/api/integrations/telegram/webhook",
        headers=tg_headers,
        json={"message": {"chat": {"id": 999888}, "text": f"/start {link_code}"}},
    )
    assert start_res.status_code == 200
    assert "linked" in start_res.get_json()["reply"].lower()

    today_res = client.post(
        "/api/integrations/telegram/webhook",
        headers=tg_headers,
        json={"message": {"chat": {"id": 999888}, "text": "/today"}},
    )
    assert "Today's Sadhana" in today_res.get_json()["reply"]

    done_res = client.post(
        "/api/integrations/telegram/webhook",
        headers=tg_headers,
        json={"message": {"chat": {"id": 999888}, "text": "done wake"}},
    )
    assert "✅ Logged" in done_res.get_json()["reply"]

    win_res = client.post(
        "/api/integrations/telegram/webhook",
        headers=tg_headers,
        json={"message": {"chat": {"id": 999888}, "text": "win: Stayed calm before dawn"}},
    )
    assert "Swadhyaya wins" in win_res.get_json()["reply"]

    # Leave challenge & circle cleanly
    assert client.delete(f"/api/challenges/{slug}/leave", headers=h1).status_code == 200
    assert client.delete(f"/api/sangha/circles/{cid}/leave", headers=h1).status_code == 200
    assert client.delete(f"/api/sangha/circles/{cid}/leave", headers=h2).status_code == 200
    assert client.post("/api/integrations/telegram/unlink", headers=h1).status_code == 200


def test_v310_rooms_coach_correlations_blueprints_push_magic_link(client):
    from app.routes.auth import _create_action_token

    reg1 = client.post(
        "/api/auth/register",
        json={"name": "Meera Test", "email": "meera31@test.local", "password": "Password@1"},
    )
    u1_id = reg1.get_json()["user"]["id"]
    h1 = {"Authorization": f"Bearer {reg1.get_json()['accessToken']}"}

    reg2 = client.post(
        "/api/auth/register",
        json={"name": "Arjun Test", "email": "arjun31@test.local", "password": "Password@2"},
    )
    h2 = {"Authorization": f"Bearer {reg2.get_json()['accessToken']}"}

    # 1. Co-Focus Rooms (Dhyana Sabha)
    r_pub = client.get("/api/rooms")
    assert r_pub.status_code == 200
    assert len(r_pub.get_json()["rooms"]) == 4

    hb = client.post(
        "/api/rooms/deep-code/heartbeat",
        headers=h1,
        json={"pillar": "artha", "statusNote": "API Sprint", "minutesLeft": 25},
    )
    assert hb.status_code == 200
    deep = next(r for r in hb.get_json()["rooms"] if r["slug"] == "deep-code")
    assert deep["activeCount"] == 1
    assert deep["participants"][0]["displayName"] == "Meera"

    lv = client.post("/api/rooms/deep-code/leave", headers=h1)
    assert lv.status_code == 200
    deep_after = next(r for r in lv.get_json()["rooms"] if r["slug"] == "deep-code")
    assert deep_after["activeCount"] == 0

    # 2. Adaptive Swadhyaya Coach + Habit x Mood Correlations + Year in Pixels
    c0 = client.get("/api/journal/coach-prompt", headers=h1)
    assert c0.status_code == 200
    assert c0.get_json()["context"] == "First reflection"

    hab = client.post("/api/habits", headers=h1, json={"title": "Morning Pranayama", "pillar": "moksha"})
    hid = hab.get_json()["habit"]["id"]
    from app.auth_utils import user_today
    from datetime import timedelta

    today = user_today()
    d0 = today.isoformat()
    d1 = (today - timedelta(days=1)).isoformat()
    d2 = (today - timedelta(days=2)).isoformat()
    client.post(f"/api/habits/{hid}/toggle", headers=h1, json={"date": d0})
    client.post(f"/api/habits/{hid}/toggle", headers=h1, json={"date": d2})
    client.post("/api/journal", headers=h1, json={"title": "Calm Dawn", "entryDate": d0, "mood": "calm"})
    client.post("/api/journal", headers=h1, json={"title": "Tough Day", "entryDate": d1, "mood": "challenged"})
    client.post("/api/journal", headers=h1, json={"title": "Grateful Walk", "entryDate": d2, "mood": "grateful"})

    c1 = client.get("/api/journal/coach-prompt", headers=h1)
    assert c1.status_code == 200
    assert len(c1.get_json()["prompt"]) > 15

    corr = client.get("/api/analytics/correlations", headers=h1)
    assert corr.status_code == 200
    cdata = corr.get_json()
    assert len(cdata["yearPixels"]) == 365
    assert cdata["bestDayOfWeek"] is not None
    assert len(cdata["correlations"]) == 1
    assert cdata["correlations"][0]["habitTitle"] == "Morning Pranayama"
    assert cdata["correlations"][0]["lift"] > 1

    # 3. Public Creator Blueprints (/api/blueprints)
    bp_res = client.post(
        "/api/blueprints",
        headers=h1,
        json={
            "title": "90-Day UPSC Calm Plan",
            "pillar": "dharma",
            "durationDays": 90,
            "milestones": ["Syllabus map", "Daily revision", "Mock tests"],
        },
    )
    assert bp_res.status_code == 201
    bp = bp_res.get_json()["blueprint"]
    slug = bp["slug"]
    assert slug and bp["authorName"] == "Meera Test"

    # Public read requires zero auth
    pub_bp = client.get(f"/api/blueprints/{slug}")
    assert pub_bp.status_code == 200
    assert pub_bp.get_json()["blueprint"]["adoptCount"] == 0

    # Other user adopts blueprint -> adoptCount increments
    ad = client.post(f"/api/blueprints/{slug}/adopt", headers=h2)
    assert ad.status_code == 201
    assert ad.get_json()["blueprint"]["adoptCount"] == 1
    assert len(ad.get_json()["goal"]["milestones"]) == 3

    # Non-owner cannot delete; owner can delete
    assert client.delete(f"/api/blueprints/{bp['id']}", headers=h2).status_code == 403
    assert client.delete(f"/api/blueprints/{bp['id']}", headers=h1).status_code == 200

    # 4. Web Push subscription endpoints
    ps = client.get("/api/integrations/push/status", headers=h1)
    assert ps.status_code == 200
    assert ps.get_json()["subscribed"] is False
    sub = client.post(
        "/api/integrations/push/subscribe",
        headers=h1,
        json={"endpoint": "https://push.example.test/sub/123", "keys": {"p256dh": "k1", "auth": "a1"}},
    )
    assert sub.status_code == 201
    assert client.get("/api/integrations/push/status", headers=h1).get_json()["subscribed"] is True
    assert client.post("/api/integrations/push/unsubscribe", headers=h1, json={}).status_code == 200

    # 5. Auth providers + Magic link request & single-use confirm
    prov = client.get("/api/auth/providers")
    assert prov.status_code == 200
    assert "demoEnabled" in prov.get_json()

    ml_req = client.post("/api/auth/magic-link/request", json={"email": "meera31@test.local"})
    assert ml_req.status_code == 200

    with client.application.app_context():
        raw_tok = _create_action_token(u1_id, "magic_login", ttl_minutes=20)
    ml_ok = client.post("/api/auth/magic-link/confirm", json={"token": raw_tok})
    assert ml_ok.status_code == 200
    assert ml_ok.get_json()["accessToken"]
    # Single-use replay rejected
    assert client.post("/api/auth/magic-link/confirm", json={"token": raw_tok}).status_code == 400


def test_v320_export_badge_profile_habit_floor_gzip(client):
    reg = client.post(
        "/api/auth/register",
        json={"name": "Kavya V32", "email": "kavya32@test.local", "password": "Password@1"},
    )
    assert reg.status_code == 201
    tok = reg.get_json()["accessToken"]
    uid = reg.get_json()["user"]["id"]
    h = {"Authorization": f"Bearer {tok}"}

    # 1. Habit 2-minute floor (microVersion) & stacking cue (stackTrigger)
    cr = client.post(
        "/api/habits",
        headers=h,
        json={
            "title": "Morning Pranayama",
            "pillar": "moksha",
            "microVersion": "3 slow breaths",
            "stackTrigger": "After morning tea",
        },
    )
    assert cr.status_code == 201
    hab = cr.get_json()["habit"]
    assert hab["microVersion"] == "3 slow breaths"
    assert hab["stackTrigger"] == "After morning tea"

    upd = client.put(
        f"/api/habits/{hab['id']}",
        headers=h,
        json={"microVersion": "5 slow breaths", "stackTrigger": "After waking up"},
    )
    assert upd.status_code == 200
    assert upd.get_json()["habit"]["microVersion"] == "5 slow breaths"
    assert upd.get_json()["habit"]["stackTrigger"] == "After waking up"

    # Toggle habit today so streak > 0
    from datetime import date
    assert client.post(f"/api/habits/{hab['id']}/toggle", headers=h, json={"date": date.today().isoformat()}).status_code == 200

    # Create a private goal & journal entry to verify GDPR export includes them AND public profile hides them
    assert client.post("/api/goals", headers=h, json={"title": "Secret Personal Goal", "pillar": "artha"}).status_code == 201
    assert client.post("/api/journal", headers=h, json={"title": "Private Diary Entry", "mood": "calm"}).status_code == 201

    # 2. GDPR full personal archive export
    exp = client.get("/api/auth/export-all", headers=h)
    assert exp.status_code == 200
    data = exp.get_json()
    assert data["profile"]["email"] == "kavya32@test.local"
    assert len(data["goals"]) == 1
    assert len(data["habits"]) == 1
    assert len(data["journalEntries"]) == 1
    assert "attachment" in exp.headers.get("Content-Disposition", "")

    # 3. Embeddable live SVG streak badge (no auth required, XML safe)
    svg = client.get(f"/api/analytics/badge/{uid}.svg")
    assert svg.status_code == 200
    assert svg.content_type.startswith("image/svg+xml")
    assert b"<svg" in svg.data and b"Sankalp" in svg.data
    assert client.get("/api/analytics/badge/999999.svg").status_code == 404

    # 4. Privacy-safe public profile (zero email / private goals / journals)
    pub = client.get(f"/api/public/users/{uid}")
    assert pub.status_code == 200
    body = pub.get_json()["profile"]
    assert body["name"] == "Kavya V32"
    assert "email" not in body
    assert "Secret Personal Goal" not in str(body)
    assert "Private Diary Entry" not in str(body)
    assert client.get("/api/public/users/999999").status_code == 404

    # 5. Google OAuth endpoint cleanly returns 503 when GOOGLE_CLIENT_ID is unconfigured
    g_res = client.post("/api/auth/google", json={"credential": "fake.jwt.token"})
    assert g_res.status_code == 503

    # 6. Gzip compression kicks in for compressible JSON responses >= 1KB
    gz = client.get("/api/auth/export-all", headers={**h, "Accept-Encoding": "gzip"})
    assert gz.status_code == 200
    if len(exp.data) >= 1024:
        assert gz.headers.get("Content-Encoding") == "gzip"
        import gzip
        assert b"kavya32@test.local" in gzip.decompress(gz.data)

    # 7. Optional push dispatcher cleanly returns 0 when VAPID / pywebpush unconfigured
    from app.push_service import send_web_push_to_user
    with client.application.app_context():
        assert send_web_push_to_user(uid, "Test", "Body") == 0


def test_v330_markdown_export_and_og_cards(client):
    reg = client.post(
        "/api/auth/register",
        json={"name": "Meera V33", "email": "meera33@test.local", "password": "Password@1"},
    )
    tok = reg.get_json()["accessToken"]
    h = {"Authorization": f"Bearer {tok}"}

    # 1. Markdown journal export (Obsidian/Notion frontmatter)
    client.post(
        "/api/journal",
        headers=h,
        json={"title": "Dawn Clarity", "mood": "calm", "gratitude": "Quiet air", "wins": "Finished reading", "lessons": "Start early"},
    )
    md_res = client.get("/api/journal/export/markdown", headers=h)
    assert md_res.status_code == 200
    assert md_res.mimetype == "text/markdown"
    assert "attachment" in md_res.headers.get("Content-Disposition", "")
    assert b"Dawn Clarity" in md_res.data and b"Quiet air" in md_res.data

    # 2. Dynamic SVG OG preview card for shared goal
    g = client.post("/api/goals", headers=h, json={"title": "Complete Gita Study", "pillar": "moksha", "progress": 50})
    gid = g.get_json()["goal"]["id"]
    sh = client.post(f"/api/goals/{gid}/share", headers=h)
    share_token = sh.get_json()["shareToken"]
    og_goal = client.get(f"/api/og/share/{share_token}.svg")
    assert og_goal.status_code == 200
    assert og_goal.content_type.startswith("image/svg+xml")
    assert b"Complete Gita Study" in og_goal.data and b"50%" in og_goal.data
    assert client.get("/api/og/share/nonexistent-token-1234.svg").status_code == 404

    # 3. Dynamic SVG OG preview card for public creator blueprint
    bp = client.post(
        "/api/blueprints",
        headers=h,
        json={"title": "21-Day Quiet Focus", "pillar": "dharma", "durationDays": 21, "milestones": ["Day 1", "Day 2"]},
    )
    assert bp.status_code == 201
    slug = bp.get_json()["blueprint"]["slug"]
    og_bp = client.get(f"/api/og/blueprint/{slug}.svg")
    assert og_bp.status_code == 200
    assert og_bp.content_type.startswith("image/svg+xml")
    assert b"21-Day Quiet Focus" in og_bp.data
    assert client.get("/api/og/blueprint/no-such-slug.svg").status_code == 404


def test_v400_png_og_pat_webcal_referrals_cohorts_moderation_reactions_ai(client):
    # 1. Register referrer & referred user -> verify referral rewards
    u1 = client.post(
        "/api/auth/register",
        json={"name": "Referrer One", "email": "ref1@test.local", "password": "Password@1"},
    )
    assert u1.status_code == 201
    h1 = {"Authorization": f"Bearer {u1.get_json()['accessToken']}"}
    ref_info = client.get("/api/auth/referrals", headers=h1)
    assert ref_info.status_code == 200
    ref_code = ref_info.get_json()["referralCode"]
    assert isinstance(ref_code, str) and len(ref_code) >= 6

    u2 = client.post(
        "/api/auth/register",
        json={"name": "Friend Two", "email": "ref2@test.local", "password": "Password@1", "referralCode": ref_code},
    )
    assert u2.status_code == 201
    ref_after = client.get("/api/auth/referrals", headers=h1).get_json()
    assert ref_after["referredCount"] == 1
    assert "sandalwood" in ref_after["unlockedSkins"]

    # 2. Personal Access Token (PAT) create -> authenticate -> revoke
    pat_res = client.post("/api/auth/tokens", headers=h1, json={"label": "Raycast CLI"})
    assert pat_res.status_code == 201
    raw_pat = pat_res.get_json()["token"]
    pat_id = pat_res.get_json()["record"]["id"]
    assert raw_pat.startswith("skp_")
    me_via_pat = client.get("/api/goals", headers={"Authorization": f"Bearer {raw_pat}"})
    assert me_via_pat.status_code == 200
    assert client.delete(f"/api/auth/tokens/{pat_id}", headers=h1).status_code == 200
    assert client.get("/api/goals", headers={"Authorization": f"Bearer {raw_pat}"}).status_code == 401

    # 3. Subscribable webcal:// feed + rotation
    cal_info = client.get("/api/calendar/feed-info", headers=h1)
    assert cal_info.status_code == 200
    path = cal_info.get_json()["path"]
    ics = client.get(path)
    assert ics.status_code == 200 and b"BEGIN:VCALENDAR" in ics.data
    rotated = client.post("/api/calendar/feed/rotate", headers=h1)
    assert rotated.status_code == 200
    assert client.get(path).status_code == 404

    # 4. PNG OG preview cards (pure stdlib PNG magic bytes)
    g = client.post("/api/goals", headers=h1, json={"title": "Morning Focus PNG", "pillar": "artha", "progress": 60})
    gid = g.get_json()["goal"]["id"]
    tok = client.post(f"/api/goals/{gid}/share", headers=h1).get_json()["shareToken"]
    og_png = client.get(f"/api/og/share/{tok}.png")
    assert og_png.status_code == 200 and og_png.data[:8] == b"\x89PNG\r\n\x1a\n"

    # 5. Blueprint gallery filter + abuse filter + report & admin moderation + cohorts
    bad_bp = client.post("/api/blueprints", headers=h1, json={"title": "Buy cheap crypto spam", "pillar": "artha"})
    assert bad_bp.status_code == 400
    good_bp = client.post("/api/blueprints", headers=h1, json={"title": "Clean UPSC Plan", "pillar": "dharma", "category": "learning"})
    assert good_bp.status_code == 201
    slug = good_bp.get_json()["blueprint"]["slug"]
    assert client.get(f"/api/og/blueprint/{slug}.png").data[:8] == b"\x89PNG\r\n\x1a\n"
    filtered = client.get("/api/templates?search=UPSC&sort=newest").get_json()["templates"]
    assert any(t["slug"] == slug for t in filtered)
    rep = client.post(f"/api/blueprints/{slug}/report", json={"reason": "Test flag"})
    assert rep.status_code == 201
    rep_id = rep.get_json()["reportId"]

    # Promote u1 to admin for cohorts + moderation checks
    from app.extensions import db
    from app.models import User

    with client.application.app_context():
        admin_u = User.query.filter_by(email="ref1@test.local").first()
        admin_u.role = "admin"
        db.session.commit()
    cohorts = client.get("/api/admin/cohorts", headers=h1)
    assert cohorts.status_code == 200
    assert cohorts.get_json()["referredSignups"] >= 1
    assert len(client.get("/api/admin/moderation", headers=h1).get_json()["reports"]) >= 1
    assert client.patch(f"/api/admin/moderation/{rep_id}", headers=h1, json={"action": "resolve"}).status_code == 200

    # 6. Co-focus live room reactions polling & OpenAPI docs
    react = client.post("/api/rooms/brahma-muhurta/react", headers=h1, json={"glyph": "🙏"})
    assert react.status_code == 201
    events = client.get("/api/rooms/brahma-muhurta/events?since_id=0").get_json()["reactions"]
    assert any(ev["glyph"] == "🙏" for ev in events)
    assert client.get("/api/openapi.json").status_code == 200
    assert client.get("/api/docs").status_code == 200

    # 7. AI starter-bundle & 3-turn coach-chat
    sb = client.post("/api/ai/starter-bundle", headers=h1, json={"pillar": "kama"})
    assert sb.status_code == 201
    assert len(sb.get_json()["habits"]) == 2
    cc = client.post(
        "/api/ai/coach-chat",
        headers=h1,
        json={"messages": [{"role": "user", "content": "I felt tired and broke my streak today"}]},
    )
    assert cc.status_code == 200
    assert cc.get_json()["reply"]
    assert "memorySummary" in cc.get_json()

    # 8. Security headers & push SSRF / cross-user hijack protection
    health = client.get("/api/health")
    assert health.headers.get("X-Content-Type-Options") == "nosniff"
    assert health.headers.get("X-Frame-Options") == "DENY"
    assert "noindex" in (health.headers.get("X-Robots-Tag") or "")

    h2 = {"Authorization": f"Bearer {u2.get_json()['accessToken']}"}
    bad_ssrf = client.post(
        "/api/integrations/push/subscribe",
        headers=h1,
        json={"endpoint": "https://169.254.169.254/latest/meta-data", "keys": {}},
    )
    assert bad_ssrf.status_code == 400
    good_ep = "https://fcm.googleapis.com/fcm/send/test-unique-sub-123"
    assert client.post("/api/integrations/push/subscribe", headers=h1, json={"endpoint": good_ep, "keys": {"p256dh": "k", "auth": "a"}}).status_code == 201
    hijack = client.post("/api/integrations/push/subscribe", headers=h2, json={"endpoint": good_ep, "keys": {"p256dh": "x", "auth": "y"}})
    assert hijack.status_code == 409


def test_v500_totp_billing_gurukul_orgs_events_seo_e2e_ogtext(client):
    import hashlib
    import hmac
    import json
    import time
    from app.extensions import db
    from app.models import Subscription, User
    from app.totp import _hotp

    # 1. Register user + TOTP 2FA setup / verify / login enforcement / disable
    reg = client.post(
        "/api/auth/register",
        json={"name": "Vikram V5", "email": "vikram5@test.local", "password": "Password@5"},
    )
    assert reg.status_code == 201
    h1 = {"Authorization": f"Bearer {reg.get_json()['accessToken']}"}

    setup = client.post("/api/auth/2fa/setup", headers=h1)
    assert setup.status_code == 200
    secret = setup.get_json()["secret"]
    assert setup.get_json()["otpauthUri"].startswith("otpauth://totp/")

    bad_v = client.post("/api/auth/2fa/verify", headers=h1, json={"code": "000000"})
    assert bad_v.status_code == 400
    valid_code = _hotp(secret, int(time.time() // 30))
    ok_v = client.post("/api/auth/2fa/verify", headers=h1, json={"code": valid_code})
    assert ok_v.status_code == 200
    assert ok_v.get_json()["totpEnabled"] is True

    # Login without totpCode returns requiresTotp without issuing tokens
    login_step1 = client.post(
        "/api/auth/login", json={"email": "vikram5@test.local", "password": "Password@5"}
    )
    assert login_step1.status_code == 200
    assert login_step1.get_json()["requiresTotp"] is True
    assert "accessToken" not in login_step1.get_json()

    login_bad = client.post(
        "/api/auth/login",
        json={"email": "vikram5@test.local", "password": "Password@5", "totpCode": "000000"},
    )
    assert login_bad.status_code == 401

    login_ok = client.post(
        "/api/auth/login",
        json={"email": "vikram5@test.local", "password": "Password@5", "totpCode": valid_code},
    )
    assert login_ok.status_code == 200
    assert login_ok.get_json()["accessToken"]

    dis = client.post("/api/auth/2fa/disable", headers=h1, json={"password": "Password@5"})
    assert dis.status_code == 200
    assert dis.get_json()["totpEnabled"] is False

    # 2. Billing plans, unconfigured preview checkout, scholarship, & HMAC webhooks
    plans = client.get("/api/billing/plans")
    assert plans.status_code == 200
    assert len(plans.get_json()["plans"]) >= 6

    preview_co = client.post("/api/billing/checkout", headers=h1, json={"planCode": "india_annual"})
    assert preview_co.status_code == 503
    assert preview_co.get_json()["mode"] == "preview"

    sch = client.post(
        "/api/billing/scholarship/apply",
        headers=h1,
        json={"institution": "Self-study", "reason": "Preparing for UPSC calmly every morning."},
    )
    assert sch.status_code == 201

    # Seed pending Razorpay + Stripe subscriptions and test HMAC-verified webhooks
    client.application.config["RAZORPAY_WEBHOOK_SECRET"] = "rzp_wh_test_secret"
    client.application.config["STRIPE_WEBHOOK_SECRET"] = "whsec_test_secret"
    with client.application.app_context():
        u = User.query.filter_by(email="vikram5@test.local").first()
        db.session.add(
            Subscription(
                user_id=u.id,
                plan_code="india_annual",
                provider="razorpay",
                provider_order_id="order_test_123",
                currency="INR",
                amount_minor=99900,
                interval="year",
                status="pending",
            )
        )
        db.session.add(
            Subscription(
                user_id=u.id,
                plan_code="global_monthly",
                provider="stripe",
                provider_order_id="cs_test_456",
                currency="USD",
                amount_minor=799,
                interval="month",
                status="pending",
            )
        )
        db.session.commit()

    rzp_body = json.dumps(
        {"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_1", "order_id": "order_test_123"}}}}
    ).encode("utf-8")
    assert client.post("/api/billing/webhook/razorpay", data=rzp_body, headers={"X-Razorpay-Signature": "bad"}).status_code == 401
    rzp_sig = hmac.new(b"rzp_wh_test_secret", rzp_body, hashlib.sha256).hexdigest()
    assert client.post("/api/billing/webhook/razorpay", data=rzp_body, headers={"X-Razorpay-Signature": rzp_sig}).status_code == 200

    st_body = json.dumps(
        {"type": "checkout.session.completed", "data": {"object": {"id": "cs_test_456", "payment_intent": "pi_456"}}}
    ).encode("utf-8")
    ts = str(int(time.time()))
    st_sig = hmac.new(b"whsec_test_secret", f"{ts}.".encode() + st_body, hashlib.sha256).hexdigest()
    assert client.post("/api/billing/webhook/stripe", data=st_body, headers={"Stripe-Signature": f"t={ts},v1={st_sig}"}).status_code == 200
    old_ts = str(int(time.time()) - 600)
    old_sig = hmac.new(b"whsec_test_secret", f"{old_ts}.".encode() + st_body, hashlib.sha256).hexdigest()
    assert client.post("/api/billing/webhook/stripe", data=st_body, headers={"Stripe-Signature": f"t={old_ts},v1={old_sig}"}).status_code == 401

    b_status = client.get("/api/billing/status", headers=h1).get_json()
    assert b_status["planTier"] == "supporter"
    assert b_status["isScholarshipSponsor"] is True

    # 3. Gurukul cohort marketplace & B2B Organization privacy-first analytics
    cohorts = client.get("/api/gurukul/cohorts")
    assert cohorts.status_code == 200
    assert cohorts.get_json()["platformFeePct"] == 15
    assert len(cohorts.get_json()["cohorts"]) >= 4

    free_slug = cohorts.get_json()["cohorts"][0]["slug"]
    assert client.post(f"/api/gurukul/cohorts/{free_slug}/enroll", headers=h1).status_code == 201

    new_cohort = client.post(
        "/api/gurukul/cohorts",
        headers=h1,
        json={"title": "Morning Gita Reading", "pillar": "moksha", "durationDays": 21, "priceINR": 299},
    )
    assert new_cohort.status_code == 201
    paid_slug = new_cohort.get_json()["cohort"]["slug"]
    assert client.post(f"/api/gurukul/cohorts/{paid_slug}/enroll", headers=h1).status_code == 503
    assert client.post("/api/billing/checkout", headers=h1, json={"cohortSlug": paid_slug}).status_code == 503

    # Webhook auto-enrolls paid Gurukul cohort subscriptions
    from app.models import CohortEnrollment

    with client.application.app_context():
        u = User.query.filter_by(email="vikram5@test.local").first()
        db.session.add(
            Subscription(
                user_id=u.id,
                plan_code=f"cohort:{paid_slug}",
                provider="razorpay",
                provider_order_id="order_cohort_789",
                currency="INR",
                amount_minor=29900,
                interval="cohort",
                status="pending",
            )
        )
        db.session.commit()
    coh_body = json.dumps(
        {"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_c1", "order_id": "order_cohort_789"}}}}
    ).encode("utf-8")
    coh_sig = hmac.new(b"rzp_wh_test_secret", coh_body, hashlib.sha256).hexdigest()
    assert client.post("/api/billing/webhook/razorpay", data=coh_body, headers={"X-Razorpay-Signature": coh_sig}).status_code == 200
    with client.application.app_context():
        u = User.query.filter_by(email="vikram5@test.local").first()
        assert CohortEnrollment.query.filter_by(user_id=u.id).count() >= 2

    # Create private journal with E2E flag (must NEVER leak in org analytics)
    je = client.post(
        "/api/journal",
        headers=h1,
        json={
            "title": "Encrypted Entry",
            "gratitude": "ENCv1:abc:def:ghi",
            "isEncrypted": True,
        },
    )
    assert je.status_code == 201
    assert je.get_json()["entry"]["isEncrypted"] is True

    org_res = client.post("/api/orgs", headers=h1, json={"name": "IIT Mindfulness Club", "orgType": "campus"})
    assert org_res.status_code == 201
    org_id = org_res.get_json()["organization"]["id"]
    invite_code = org_res.get_json()["organization"]["inviteCode"]

    reg2 = client.post(
        "/api/auth/register",
        json={"name": "Student Two", "email": "stu2@test.local", "password": "Password@5"},
    )
    h2 = {"Authorization": f"Bearer {reg2.get_json()['accessToken']}"}
    assert client.post("/api/orgs/join", headers=h2, json={"inviteCode": invite_code}).status_code == 200
    assert client.get(f"/api/orgs/{org_id}/analytics", headers=h2).status_code == 403
    org_an = client.get(f"/api/orgs/{org_id}/analytics", headers=h1)
    assert org_an.status_code == 200
    assert org_an.get_json()["metrics"]["memberCount"] == 2
    assert "Encrypted Entry" not in org_an.get_data(as_text=True)

    # 4. Cookieless funnel events & admin cohorts aggregation
    assert client.post("/api/events", json={"event": "unsupported_event"}).status_code == 400
    assert client.post("/api/events", json={"event": "shortcut_used", "meta": {"combo": "g+d"}}).status_code == 201
    with client.application.app_context():
        User.query.filter_by(email="vikram5@test.local").first().role = "admin"
        db.session.commit()
    cohorts_admin = client.get("/api/admin/cohorts", headers=h1)
    assert cohorts_admin.status_code == 200
    assert cohorts_admin.get_json()["funnelEvents"]["shortcut_used"] >= 1

    # 5. Dynamic SEO sitemap, meta resolver, and upgraded PNG OG card text rendering (+ Indic fallback)
    sm = client.get("/api/seo/sitemap.xml")
    assert sm.status_code == 200
    assert "Varanasi" in sm.get_data(as_text=True)
    assert "noindex" not in (sm.headers.get("X-Robots-Tag") or "")

    meta = client.get("/api/seo/meta?path=/pricing")
    assert meta.status_code == 200
    assert "Pricing" in meta.get_json()["title"]

    from app.og_png import render_heritage_png

    png = render_heritage_png(progress=65, pillar="artha", title="MASTER DSA", subtitle="65% COMPLETE")
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(png) > 4000
    png_hi = render_heritage_png(progress=50, pillar="dharma", title="संकल्प साधना", subtitle="50%")
    assert png_hi.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(png_hi) > 4000


