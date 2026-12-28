import csv
import io
import json
import os
from flask import Blueprint, request, jsonify, Response, send_file, current_app
from ..extensions import db, cache, check_redis_connection
from ..models import (
    Goal,
    Milestone,
    JournalEntry,
    ExportJob,
    PURUSHARTHAS,
    GOAL_PRIORITIES,
    GOAL_STATUSES,
    GOAL_CATEGORIES,
    utcnow,
)
from ..auth_utils import active_user_required, current_user, log_activity
from ..tasks import generate_goals_csv_export, execute_goals_csv_export
from ..validators import parse_int, parse_iso_date, sanitize_csv_cell, unescape_csv_cell, paginate_list

goals_bp = Blueprint("goals", __name__, url_prefix="/api/goals")


def _clean_tags(tags_value) -> str:
    if isinstance(tags_value, list):
        return ",".join(str(t).strip()[:32] for t in tags_value if str(t).strip())
    if isinstance(tags_value, str):
        return ",".join(t.strip()[:32] for t in tags_value.split(",") if t.strip())
    return ""


def _invalidate_user_cache(user_id: int):
    cache.delete(f"analytics_user_{user_id}")
    cache.delete("admin_overview_stats")


@goals_bp.get("")
@active_user_required
def list_goals():
    user = current_user()
    query = Goal.query.filter_by(user_id=user.id)

    search = (request.args.get("search") or "").strip().lower()
    pillar = (request.args.get("pillar") or "").strip().lower()
    category = (request.args.get("category") or "").strip().lower()
    priority = (request.args.get("priority") or "").strip().lower()
    status = (request.args.get("status") or "").strip().lower()
    overdue_only = (request.args.get("overdue") or "").strip().lower() == "true"
    sort_by = (request.args.get("sort") or "newest").strip().lower()

    if pillar in PURUSHARTHAS:
        query = query.filter_by(pillar=pillar)
    if category in GOAL_CATEGORIES:
        query = query.filter_by(category=category)
    if priority in GOAL_PRIORITIES:
        query = query.filter_by(priority=priority)
    if status in GOAL_STATUSES:
        query = query.filter_by(status=status)

    goals = query.all()
    if overdue_only:
        goals = [g for g in goals if g.is_overdue]
    if search:
        goals = [
            g
            for g in goals
            if search in g.title.lower()
            or search in g.description.lower()
            or search in g.tags.lower()
            or search in g.intention.lower()
        ]

    priority_rank = {"high": 0, "medium": 1, "low": 2}
    if sort_by == "deadline":
        goals.sort(key=lambda g: (g.target_date is None or g.target_date == "", g.target_date or "9999-12-31"))
    elif sort_by == "progress_desc":
        goals.sort(key=lambda g: g.progress, reverse=True)
    elif sort_by == "progress_asc":
        goals.sort(key=lambda g: g.progress)
    elif sort_by == "priority":
        goals.sort(key=lambda g: priority_rank.get(g.priority, 3))
    else:
        goals.sort(key=lambda g: g.updated_at or g.created_at, reverse=True)

    try:
        page_items, meta = paginate_list(goals, request.args, default_per_page=24)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"goals": [g.to_dict() for g in page_items], "pagination": meta})


@goals_bp.post("")
@active_user_required
def create_goal():
    user = current_user()
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Goal title is required."}), 400

    pillar = str(data.get("pillar") or "dharma").lower()
    if pillar not in PURUSHARTHAS:
        pillar = "dharma"
    category = str(data.get("category") or "personal").lower()
    if category not in GOAL_CATEGORIES:
        category = "personal"
    priority = str(data.get("priority") or "medium").lower()
    if priority not in GOAL_PRIORITIES:
        priority = "medium"
    status = str(data.get("status") or "active").lower()
    if status not in GOAL_STATUSES:
        status = "active"

    try:
        progress = parse_int(data.get("progress"), 0, min_val=0, max_val=100)
        target_date = parse_iso_date(data.get("targetDate"))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    raw_milestones = data.get("milestones") or []
    if not isinstance(raw_milestones, list):
        return jsonify({"error": "Milestones must be a list."}), 400

    goal = Goal(
        user_id=user.id,
        title=title[:200],
        description=(data.get("description") or "").strip(),
        intention=(data.get("intention") or "").strip(),
        pillar=pillar,
        category=category,
        priority=priority,
        status=status,
        progress=100 if status == "completed" else progress,
        target_date=target_date,
        tags=_clean_tags(data.get("tags", "")),
        notes=(data.get("notes") or "").strip(),
    )
    db.session.add(goal)
    db.session.flush()

    for idx, m in enumerate(raw_milestones):
        m_title = (m.get("title") if isinstance(m, dict) else str(m)).strip()
        if m_title:
            m_done = True if status == "completed" else (bool(m.get("completed", False)) if isinstance(m, dict) else False)
            db.session.add(
                Milestone(
                    goal_id=goal.id,
                    title=m_title[:220],
                    completed=m_done,
                    position=idx,
                    completed_at=utcnow() if m_done else None,
                )
            )
    db.session.flush()
    db.session.refresh(goal)
    if goal.milestones:
        goal.recalc_progress_from_milestones()
    db.session.commit()

    _invalidate_user_cache(user.id)
    log_activity("GOAL_CREATED", f"Created Sankalp: '{goal.title}'", user, "success")
    return jsonify({"goal": goal.to_dict()}), 201


@goals_bp.get("/<int:goal_id>")
@active_user_required
def get_goal(goal_id: int):
    user = current_user()
    goal = db.session.get(Goal, goal_id)
    if not goal or (goal.user_id != user.id and not user.is_admin):
        return jsonify({"error": "Goal not found."}), 404
    return jsonify({"goal": goal.to_dict()})


@goals_bp.put("/<int:goal_id>")
@active_user_required
def update_goal(goal_id: int):
    user = current_user()
    goal = db.session.get(Goal, goal_id)
    if not goal or (goal.user_id != user.id and not user.is_admin):
        return jsonify({"error": "Goal not found."}), 404

    data = request.get_json(silent=True) or {}
    if "title" in data:
        title = (data["title"] or "").strip()
        if not title:
            return jsonify({"error": "Goal title cannot be empty."}), 400
        goal.title = title[:200]
    if "description" in data:
        goal.description = (data["description"] or "").strip()
    if "intention" in data:
        goal.intention = (data["intention"] or "").strip()
    if data.get("pillar") in PURUSHARTHAS:
        goal.pillar = data["pillar"]
    if data.get("category") in GOAL_CATEGORIES:
        goal.category = data["category"]
    if data.get("priority") in GOAL_PRIORITIES:
        goal.priority = data["priority"]
    if "targetDate" in data:
        try:
            goal.target_date = parse_iso_date(data["targetDate"])
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
    if "tags" in data:
        goal.tags = _clean_tags(data["tags"])
    if "notes" in data:
        goal.notes = (data["notes"] or "").strip()

    old_status = goal.status
    if data.get("status") in GOAL_STATUSES:
        goal.status = data["status"]
        if goal.status == "completed":
            goal.progress = 100
        elif goal.status == "active" and old_status == "completed" and "progress" not in data and not goal.milestones:
            goal.progress = 0

    if "progress" in data and data.get("progress") is not None:
        try:
            prog = parse_int(data["progress"], min_val=0, max_val=100)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        goal.progress = prog
        if prog == 100:
            goal.status = "completed"
        elif prog > 0 and goal.status == "active":
            goal.status = "in_progress"
        elif prog < 100 and goal.status == "completed":
            goal.status = "in_progress"

    if "milestones" in data:
        if not isinstance(data["milestones"], list):
            return jsonify({"error": "Milestones must be a list."}), 400
        Milestone.query.filter_by(goal_id=goal.id).delete()
        db.session.flush()
        for idx, m in enumerate(data["milestones"]):
            m_title = (m.get("title") if isinstance(m, dict) else str(m)).strip()
            if m_title:
                m_done = bool(m.get("completed", False)) if isinstance(m, dict) else False
                db.session.add(
                    Milestone(
                        goal_id=goal.id,
                        title=m_title[:220],
                        completed=m_done,
                        position=idx,
                        completed_at=utcnow() if m_done else None,
                    )
                )
        db.session.flush()
        db.session.refresh(goal)
        if goal.milestones:
            goal.recalc_progress_from_milestones()
    elif goal.status == "completed" and old_status != "completed" and goal.milestones:
        now = utcnow()
        for ms in goal.milestones:
            if not ms.completed:
                ms.completed = True
                ms.completed_at = now
        goal.progress = 100

    db.session.commit()
    _invalidate_user_cache(goal.user_id)

    if old_status != "completed" and goal.status == "completed":
        log_activity("GOAL_COMPLETED", f"Completed Sankalp: '{goal.title}'", user, "success")
    else:
        log_activity("GOAL_UPDATED", f"Updated Sankalp: '{goal.title}'", user, "info")

    return jsonify({"goal": goal.to_dict()})


@goals_bp.delete("/<int:goal_id>")
@active_user_required
def delete_goal(goal_id: int):
    user = current_user()
    goal = db.session.get(Goal, goal_id)
    if not goal or (goal.user_id != user.id and not user.is_admin):
        return jsonify({"error": "Goal not found."}), 404
    title = goal.title
    owner_id = goal.user_id
    from ..models import FocusSession, Habit

    JournalEntry.query.filter_by(goal_id=goal.id).update({"goal_id": None})
    Habit.query.filter_by(goal_id=goal.id).update({"goal_id": None})
    FocusSession.query.filter_by(goal_id=goal.id).update({"goal_id": None})
    db.session.delete(goal)
    db.session.commit()
    _invalidate_user_cache(owner_id)
    log_activity("GOAL_DELETED", f"Deleted Sankalp: '{title}'", user, "warning")
    return jsonify({"message": "Goal deleted."})


@goals_bp.post("/<int:goal_id>/duplicate")
@active_user_required
def duplicate_goal(goal_id: int):
    user = current_user()
    source = db.session.get(Goal, goal_id)
    if not source or source.user_id != user.id:
        return jsonify({"error": "Goal not found."}), 404
    copy = Goal(
        user_id=user.id,
        title=f"{source.title} (Copy)"[:200],
        description=source.description,
        intention=source.intention,
        pillar=source.pillar,
        category=source.category,
        priority=source.priority,
        status="active",
        progress=0,
        target_date=source.target_date,
        tags=source.tags,
        notes=source.notes,
    )
    db.session.add(copy)
    db.session.flush()
    for idx, m in enumerate(source.milestones):
        db.session.add(Milestone(goal_id=copy.id, title=m.title, completed=False, position=idx))
    db.session.commit()
    _invalidate_user_cache(user.id)
    log_activity("GOAL_DUPLICATED", f"Duplicated Sankalp: '{source.title}'", user, "info")
    return jsonify({"goal": copy.to_dict()}), 201


@goals_bp.post("/<int:goal_id>/milestones")
@active_user_required
def add_milestone(goal_id: int):
    user = current_user()
    goal = db.session.get(Goal, goal_id)
    if not goal or goal.user_id != user.id:
        return jsonify({"error": "Goal not found."}), 404
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Milestone title is required."}), 400
    pos = len(goal.milestones)
    ms = Milestone(goal_id=goal.id, title=title[:220], completed=False, position=pos)
    db.session.add(ms)
    db.session.flush()
    db.session.refresh(goal)
    goal.recalc_progress_from_milestones()
    db.session.commit()
    _invalidate_user_cache(user.id)
    return jsonify({"goal": goal.to_dict(), "milestone": ms.to_dict()}), 201


@goals_bp.patch("/<int:goal_id>/milestones/<int:milestone_id>")
@active_user_required
def toggle_milestone(goal_id: int, milestone_id: int):
    user = current_user()
    goal = db.session.get(Goal, goal_id)
    if not goal or goal.user_id != user.id:
        return jsonify({"error": "Goal not found."}), 404
    ms = db.session.get(Milestone, milestone_id)
    if not ms or ms.goal_id != goal.id:
        return jsonify({"error": "Milestone not found."}), 404
    old_status = goal.status
    data = request.get_json(silent=True) or {}
    if "title" in data and (data["title"] or "").strip():
        ms.title = data["title"].strip()[:220]
    if "completed" in data:
        ms.completed = bool(data["completed"])
    else:
        ms.completed = not ms.completed
    ms.completed_at = utcnow() if ms.completed else None
    db.session.flush()
    db.session.refresh(goal)
    goal.recalc_progress_from_milestones()
    db.session.commit()
    _invalidate_user_cache(user.id)
    if old_status != "completed" and goal.status == "completed":
        log_activity("GOAL_COMPLETED", f"Completed Sankalp via milestones: '{goal.title}'", user, "success")
    return jsonify({"goal": goal.to_dict()})


@goals_bp.delete("/<int:goal_id>/milestones/<int:milestone_id>")
@active_user_required
def delete_milestone(goal_id: int, milestone_id: int):
    user = current_user()
    goal = db.session.get(Goal, goal_id)
    if not goal or goal.user_id != user.id:
        return jsonify({"error": "Goal not found."}), 404
    ms = db.session.get(Milestone, milestone_id)
    if not ms or ms.goal_id != goal.id:
        return jsonify({"error": "Milestone not found."}), 404
    db.session.delete(ms)
    db.session.flush()
    db.session.refresh(goal)
    goal.recalc_progress_from_milestones()
    db.session.commit()
    _invalidate_user_cache(user.id)
    return jsonify({"goal": goal.to_dict()})


@goals_bp.get("/export/json")
@active_user_required
def export_json():
    user = current_user()
    goals = Goal.query.filter_by(user_id=user.id).order_by(Goal.created_at.desc()).all()
    payload = {
        "exportedAt": utcnow().isoformat(),
        "user": user.email,
        "count": len(goals),
        "goals": [g.to_dict() for g in goals],
    }
    return Response(
        json.dumps(payload, indent=2),
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=sankalp_goals.json"},
    )


@goals_bp.get("/export/csv")
@active_user_required
def export_csv():
    user = current_user()
    goals = Goal.query.filter_by(user_id=user.id).order_by(Goal.created_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["ID", "Title", "Pillar", "Category", "Priority", "Status", "Progress %", "Target Date", "Tags"]
    )
    for g in goals:
        writer.writerow(
            [
                g.id,
                sanitize_csv_cell(g.title),
                g.pillar,
                g.category,
                g.priority,
                g.status,
                g.progress,
                g.target_date or "",
                sanitize_csv_cell(g.tags),
            ]
        )
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=sankalp_goals.csv"},
    )


@goals_bp.post("/export/async")
@active_user_required
def request_async_export():
    """Dispatches a Celery CSV export job via Redis broker (with graceful fallback)."""
    user = current_user()
    job = ExportJob(user_id=user.id, job_type="goals_csv", status="pending", message="Queued...")
    db.session.add(job)
    db.session.commit()

    redis_ok, _ = check_redis_connection(current_app.config["REDIS_URL"])
    if redis_ok and not current_app.config.get("CELERY_TASK_ALWAYS_EAGER"):
        task = generate_goals_csv_export.delay(job.id)
        job.celery_task_id = task.id
        job.message = "Dispatched to Celery worker via Redis."
        db.session.commit()
    else:
        execute_goals_csv_export(job.id)
        db.session.refresh(job)

    return jsonify({"job": job.to_dict()}), 202


@goals_bp.get("/export/jobs")
@active_user_required
def list_export_jobs():
    user = current_user()
    jobs = (
        ExportJob.query.filter_by(user_id=user.id)
        .order_by(ExportJob.created_at.desc())
        .limit(10)
        .all()
    )
    return jsonify({"jobs": [j.to_dict() for j in jobs]})


@goals_bp.get("/export/jobs/<int:job_id>/download")
@active_user_required
def download_export_job(job_id: int):
    user = current_user()
    job = db.session.get(ExportJob, job_id)
    if not job or job.user_id != user.id:
        return jsonify({"error": "Export job not found."}), 404
    if job.csv_content:
        return Response(
            job.csv_content,
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment; filename=sankalp_goals_export_{job.id}.csv"},
        )
    if job.file_path and os.path.exists(job.file_path):
        return send_file(
            job.file_path,
            as_attachment=True,
            download_name=f"sankalp_goals_export_{job.id}.csv",
            mimetype="text/csv",
        )
    return jsonify({"error": "Export file is not ready."}), 404


@goals_bp.post("/import")
@active_user_required
def import_goals():
    """Bulk-import goals from exported JSON or CSV (capped at 200 goals per request)."""
    user = current_user()
    rows: list[dict] = []

    if request.files.get("file"):
        upload = request.files["file"]
        raw_text = upload.read().decode("utf-8-sig", errors="replace")
        filename = (upload.filename or "").lower()
    else:
        raw_text = ""
        filename = ""

    if raw_text and (filename.endswith(".csv") or (not raw_text.lstrip().startswith(("{", "[")))):
        reader = csv.DictReader(io.StringIO(raw_text))
        for r in reader:
            rows.append(
                {
                    "title": unescape_csv_cell(r.get("Title") or r.get("title") or ""),
                    "description": unescape_csv_cell(r.get("Description") or r.get("description") or ""),
                    "intention": unescape_csv_cell(r.get("Intention") or r.get("intention") or ""),
                    "pillar": r.get("Pillar (Purushartha)") or r.get("Pillar") or r.get("pillar") or "dharma",
                    "category": r.get("Category") or r.get("category") or "personal",
                    "priority": r.get("Priority") or r.get("priority") or "medium",
                    "status": r.get("Status") or r.get("status") or "active",
                    "progress": r.get("Progress %") or r.get("Progress") or r.get("progress") or 0,
                    "targetDate": r.get("Target Date") or r.get("targetDate") or "",
                    "tags": unescape_csv_cell(r.get("Tags") or r.get("tags") or ""),
                }
            )
    else:
        if raw_text:
            try:
                parsed = json.loads(raw_text)
            except ValueError:
                return jsonify({"error": "Uploaded file is not valid JSON or CSV."}), 400
        else:
            parsed = request.get_json(silent=True) or {}
        if isinstance(parsed, list):
            rows = parsed
        elif isinstance(parsed, dict) and isinstance(parsed.get("goals"), list):
            rows = parsed["goals"]
        else:
            return jsonify({"error": "Provide a JSON object with a 'goals' array or a CSV file."}), 400

    if not rows:
        return jsonify({"error": "No goals found to import."}), 400
    if len(rows) > 200:
        return jsonify({"error": "Import is limited to 200 goals per request."}), 400

    created = 0
    for raw in rows:
        if not isinstance(raw, dict):
            continue
        title = str(raw.get("title") or "").strip()
        if not title:
            continue
        # Preserve literal title text safely (no formula execution on server side)
        pillar = str(raw.get("pillar") or "dharma").strip().lower()
        if pillar not in PURUSHARTHAS:
            pillar = "dharma"
        category = str(raw.get("category") or "personal").strip().lower()
        if category not in GOAL_CATEGORIES:
            category = "personal"
        priority = str(raw.get("priority") or "medium").strip().lower()
        if priority not in GOAL_PRIORITIES:
            priority = "medium"
        status = str(raw.get("status") or "active").strip().lower()
        if status not in GOAL_STATUSES:
            status = "active"
        try:
            progress = parse_int(raw.get("progress"), 0, min_val=0, max_val=100)
        except ValueError:
            progress = 0
        try:
            target_date = parse_iso_date(raw.get("targetDate"))
        except ValueError:
            target_date = None

        g = Goal(
            user_id=user.id,
            title=title[:200],
            description=str(raw.get("description") or "").strip(),
            intention=str(raw.get("intention") or "").strip(),
            pillar=pillar,
            category=category,
            priority=priority,
            status=status,
            progress=100 if status == "completed" else progress,
            target_date=target_date,
            tags=_clean_tags(raw.get("tags", "")),
            notes=str(raw.get("notes") or "").strip(),
        )
        db.session.add(g)
        db.session.flush()
        raw_ms = raw.get("milestones")
        if isinstance(raw_ms, list):
            for idx, m in enumerate(raw_ms):
                m_title = (m.get("title") if isinstance(m, dict) else str(m)).strip()
                if m_title:
                    m_done = bool(m.get("completed", False)) if isinstance(m, dict) else False
                    db.session.add(
                        Milestone(
                            goal_id=g.id,
                            title=m_title[:220],
                            completed=m_done,
                            position=idx,
                            completed_at=utcnow() if m_done else None,
                        )
                    )
            db.session.flush()
            db.session.refresh(g)
            if g.milestones:
                g.recalc_progress_from_milestones()
        created += 1

    db.session.commit()
    _invalidate_user_cache(user.id)
    log_activity("GOALS_IMPORTED", f"Imported {created} Sankalps.", user, "success")
    return jsonify({"importedCount": created, "message": f"Imported {created} Sankalp goals."}), 201


@goals_bp.post("/<int:goal_id>/share")
@active_user_required
def enable_share_link(goal_id: int):
    import secrets

    user = current_user()
    goal = db.session.get(Goal, goal_id)
    if not goal or goal.user_id != user.id:
        return jsonify({"error": "Goal not found."}), 404
    if not goal.share_token:
        goal.share_token = secrets.token_urlsafe(24)
        db.session.commit()
        log_activity("GOAL_SHARED", f"Enabled Sangha share link for '{goal.title}'", user, "info")
    return jsonify({"shareToken": goal.share_token, "sharePath": f"/share/{goal.share_token}", "goal": goal.to_dict()})


@goals_bp.delete("/<int:goal_id>/share")
@active_user_required
def disable_share_link(goal_id: int):
    user = current_user()
    goal = db.session.get(Goal, goal_id)
    if not goal or goal.user_id != user.id:
        return jsonify({"error": "Goal not found."}), 404
    goal.share_token = None
    db.session.commit()
    log_activity("GOAL_UNSHARED", f"Revoked Sangha share link for '{goal.title}'", user, "info")
    return jsonify({"shareToken": None, "goal": goal.to_dict()})
