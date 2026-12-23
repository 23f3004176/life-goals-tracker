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
