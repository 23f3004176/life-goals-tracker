from datetime import datetime, date, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from .extensions import db


def utcnow():
    return datetime.now(timezone.utc)


PURUSHARTHAS = ("dharma", "artha", "kama", "moksha")
GOAL_PRIORITIES = ("high", "medium", "low")
GOAL_STATUSES = ("active", "in_progress", "paused", "completed")
GOAL_CATEGORIES = (
    "career",
    "education",
    "health",
    "financial",
    "personal",
    "relationships",
    "spiritual",
    "creative",
)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")  # 'user' | 'admin'
    status = db.Column(db.String(20), nullable=False, default="active")  # 'active' | 'suspended'
    title = db.Column(db.String(120), nullable=False, default="Aspirant")
    motto = db.Column(
        db.String(260),
        nullable=False,
        default="Steady effort transforms noble intention into living reality.",
    )
    preferred_theme = db.Column(db.String(20), nullable=False, default="light")
    daily_focus_time = db.Column(db.String(40), nullable=False, default="05:30 AM (Brahma Muhurta)")
    timezone = db.Column(db.String(64), nullable=False, default="Asia/Kolkata", server_default="Asia/Kolkata")
    token_version = db.Column(db.Integer, nullable=False, default=1, server_default="1")
    email_verified = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    digest_enabled = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())
    telegram_chat_id = db.Column(db.String(64), nullable=True, unique=True)
    telegram_link_code = db.Column(db.String(32), nullable=True, unique=True)
    preferred_locale = db.Column(db.String(16), nullable=False, default="en", server_default="en")
    webcal_token = db.Column(db.String(64), nullable=True, unique=True, index=True)
    referral_code = db.Column(db.String(16), nullable=True, unique=True, index=True)
    referred_by_id = db.Column(db.Integer, nullable=True, index=True)
    plan_tier = db.Column(db.String(20), nullable=False, default="free", server_default="free")
    plan_expires_at = db.Column(db.DateTime(timezone=True), nullable=True)
    totp_secret = db.Column(db.String(64), nullable=True)
    totp_enabled = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    is_scholarship_sponsor = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    last_login_at = db.Column(db.DateTime(timezone=True), nullable=True)

    goals = db.relationship("Goal", backref="owner", lazy="dynamic", cascade="all, delete-orphan")
    habits = db.relationship("Habit", backref="owner", lazy="dynamic", cascade="all, delete-orphan")
    journal_entries = db.relationship(
        "JournalEntry", backref="owner", lazy="dynamic", cascade="all, delete-orphan"
    )
    notifications = db.relationship(
        "Notification", backref="owner", lazy="dynamic", cascade="all, delete-orphan"
    )
    export_jobs = db.relationship(
        "ExportJob", backref="owner", lazy="dynamic", cascade="all, delete-orphan"
    )
    action_tokens = db.relationship(
        "ActionToken", backref="owner", lazy="dynamic", cascade="all, delete-orphan"
    )
    focus_sessions = db.relationship(
        "FocusSession", backref="owner", lazy="dynamic", cascade="all, delete-orphan"
    )

    def set_password(self, raw_password: str):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    def to_dict(self, include_stats: bool = False):
        data = {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "isAdmin": self.is_admin,
            "status": self.status,
            "title": self.title,
            "motto": self.motto,
            "preferredTheme": self.preferred_theme,
            "preferredLocale": self.preferred_locale or "en",
            "dailyFocusTime": self.daily_focus_time,
            "timezone": self.timezone or "Asia/Kolkata",
            "emailVerified": bool(self.email_verified),
            "digestEnabled": bool(self.digest_enabled),
            "referralCode": self.referral_code,
            "planTier": self.plan_tier or "free",
            "planExpiresAt": self.plan_expires_at.isoformat() if self.plan_expires_at else None,
            "totpEnabled": bool(self.totp_enabled),
            "isScholarshipSponsor": bool(self.is_scholarship_sponsor),
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "lastLoginAt": self.last_login_at.isoformat() if self.last_login_at else None,
        }
        if include_stats:
            from sqlalchemy import func

            total_goals = db.session.query(func.count(Goal.id)).filter(Goal.user_id == self.id).scalar() or 0
            completed_goals = (
                db.session.query(func.count(Goal.id))
                .filter(Goal.user_id == self.id, Goal.status == "completed")
                .scalar()
                or 0
            )
            avg_raw = (
                db.session.query(func.avg(Goal.progress)).filter(Goal.user_id == self.id).scalar()
            )
            avg_progress = round(float(avg_raw)) if avg_raw is not None else 0
            habits_count = db.session.query(func.count(Habit.id)).filter(Habit.user_id == self.id).scalar() or 0
            journal_count = (
                db.session.query(func.count(JournalEntry.id))
                .filter(JournalEntry.user_id == self.id)
                .scalar()
                or 0
            )
            data["stats"] = {
                "totalGoals": total_goals,
                "completedGoals": completed_goals,
                "avgProgress": avg_progress,
                "habitsCount": habits_count,
                "journalCount": journal_count,
            }
        return data


class Goal(db.Model):
    __tablename__ = "goals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    intention = db.Column(db.Text, nullable=False, default="")  # The "Why" / Sankalp
    pillar = db.Column(db.String(20), nullable=False, default="dharma", index=True)
    category = db.Column(db.String(40), nullable=False, default="personal", index=True)
    priority = db.Column(db.String(20), nullable=False, default="medium")
    status = db.Column(db.String(20), nullable=False, default="active", index=True)
    progress = db.Column(db.Integer, nullable=False, default=0)
    target_date = db.Column(db.String(20), nullable=True)  # YYYY-MM-DD
    tags = db.Column(db.String(300), nullable=False, default="")
    notes = db.Column(db.Text, nullable=False, default="")
    flagged = db.Column(db.Boolean, nullable=False, default=False)
    share_token = db.Column(db.String(64), unique=True, nullable=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    milestones = db.relationship(
        "Milestone",
        backref="goal",
        lazy="joined",
        cascade="all, delete-orphan",
        order_by="Milestone.position, Milestone.id",
    )

    def recalc_progress_from_milestones(self):
        items = list(self.milestones)
        if not items:
            return
        done = sum(1 for m in items if m.completed)
        pct = round((done / len(items)) * 100)
        self.progress = pct
        if pct == 100:
            self.status = "completed"
        elif pct > 0 and self.status == "active":
            self.status = "in_progress"
        elif pct < 100 and self.status == "completed":
            self.status = "in_progress"

    @property
    def is_overdue(self) -> bool:
        if not self.target_date or self.status == "completed":
            return False
        try:
            return date.fromisoformat(self.target_date) < date.today()
        except ValueError:
            return False

    def to_dict(self, include_owner: bool = False):
        data = {
            "id": self.id,
            "userId": self.user_id,
            "title": self.title,
            "description": self.description,
            "intention": self.intention,
            "pillar": self.pillar,
            "category": self.category,
            "priority": self.priority,
            "status": self.status,
            "progress": self.progress,
            "targetDate": self.target_date,
            "tags": [t.strip() for t in self.tags.split(",") if t.strip()],
            "notes": self.notes,
            "flagged": self.flagged,
            "shareToken": self.share_token,
            "isOverdue": self.is_overdue,
            "milestones": [m.to_dict() for m in self.milestones],
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_owner and self.owner:
            data["ownerName"] = self.owner.name
            data["ownerEmail"] = self.owner.email
        return data

    def to_public_dict(self):
        """Read-only snapshot safe for public Sangha share links (no email or private notes)."""
        return {
            "title": self.title,
            "description": self.description,
            "intention": self.intention,
            "pillar": self.pillar,
            "category": self.category,
            "priority": self.priority,
            "status": self.status,
            "progress": self.progress,
            "targetDate": self.target_date,
            "ownerName": self.owner.name if self.owner else "Aspirant",
            "milestones": [
                {"title": m.title, "completed": m.completed} for m in self.milestones
            ],
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }


class Milestone(db.Model):
    __tablename__ = "milestones"

    id = db.Column(db.Integer, primary_key=True)
    goal_id = db.Column(db.Integer, db.ForeignKey("goals.id"), nullable=False, index=True)
    title = db.Column(db.String(220), nullable=False)
    completed = db.Column(db.Boolean, nullable=False, default=False)
    position = db.Column(db.Integer, nullable=False, default=0)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "goalId": self.goal_id,
            "title": self.title,
            "completed": self.completed,
            "position": self.position,
            "completedAt": self.completed_at.isoformat() if self.completed_at else None,
        }


class Habit(db.Model):
    __tablename__ = "habits"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    sanskrit_name = db.Column(db.String(120), nullable=False, default="")
    pillar = db.Column(db.String(20), nullable=False, default="dharma")
    time_of_day = db.Column(db.String(40), nullable=False, default="Morning")
    target_per_week = db.Column(db.Integer, nullable=False, default=7)
    grace_days_per_week = db.Column(db.Integer, nullable=False, default=1, server_default="1")
    micro_version = db.Column(db.String(160), nullable=False, default="", server_default="")
    stack_trigger = db.Column(db.String(160), nullable=False, default="", server_default="")
    goal_id = db.Column(db.Integer, db.ForeignKey("goals.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    logs = db.relationship("HabitLog", backref="habit", lazy="dynamic", cascade="all, delete-orphan")
    linked_goal = db.relationship("Goal", foreign_keys=[goal_id])

    def completed_dates(self) -> set[str]:
        return {log.log_date for log in self.logs.all() if log.completed}

    def calculate_streak(self, dates: set[str] | None = None, today: date | None = None) -> int:
        from datetime import timedelta

        dates = dates if dates is not None else self.completed_dates()
        if not dates:
            return 0
        streak = 0
        misses_remaining = max(0, int(self.grace_days_per_week or 0))
        cursor = today or date.today()
        if cursor.isoformat() not in dates:
            cursor = cursor - timedelta(days=1)
        while True:
            if cursor.isoformat() in dates:
                streak += 1
                cursor = cursor - timedelta(days=1)
            elif misses_remaining > 0 and (cursor - timedelta(days=1)).isoformat() in dates:
                misses_remaining -= 1
                cursor = cursor - timedelta(days=1)
            else:
                break
        return streak

    def to_dict(self, last_days: list[str] | None = None, today: date | None = None):
        dates = self.completed_dates()
        return {
            "id": self.id,
            "title": self.title,
            "sanskritName": self.sanskrit_name,
            "pillar": self.pillar,
            "timeOfDay": self.time_of_day,
            "targetPerWeek": self.target_per_week,
            "graceDaysPerWeek": int(self.grace_days_per_week or 0),
            "microVersion": self.micro_version or "",
            "stackTrigger": self.stack_trigger or "",
            "goalId": self.goal_id,
            "goalTitle": self.linked_goal.title if self.linked_goal else None,
            "streak": self.calculate_streak(dates, today=today),
            "completedDates": sorted(dates),
            "weekStatus": (
                {d: d in dates for d in last_days} if last_days is not None else {}
            ),
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class HabitLog(db.Model):
    __tablename__ = "habit_logs"
    __table_args__ = (db.UniqueConstraint("habit_id", "log_date", name="uq_habit_log_date"),)

    id = db.Column(db.Integer, primary_key=True)
    habit_id = db.Column(db.Integer, db.ForeignKey("habits.id"), nullable=False, index=True)
    log_date = db.Column(db.String(20), nullable=False)  # YYYY-MM-DD
    completed = db.Column(db.Boolean, nullable=False, default=True)


class JournalEntry(db.Model):
    __tablename__ = "journal_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    entry_date = db.Column(db.String(20), nullable=False, default=lambda: date.today().isoformat())
    title = db.Column(db.String(200), nullable=False)
    mood = db.Column(db.String(30), nullable=False, default="determined")
    gratitude = db.Column(db.Text, nullable=False, default="")
    wins = db.Column(db.Text, nullable=False, default="")
    lessons = db.Column(db.Text, nullable=False, default="")
    goal_id = db.Column(db.Integer, db.ForeignKey("goals.id", ondelete="SET NULL"), nullable=True)
    is_encrypted = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    linked_goal = db.relationship("Goal", lazy="joined", foreign_keys=[goal_id])

    def to_dict(self):
        return {
            "id": self.id,
            "entryDate": self.entry_date,
            "title": self.title,
            "mood": self.mood,
            "gratitude": self.gratitude,
            "wins": self.wins,
            "lessons": self.lessons,
            "goalId": self.goal_id,
            "goalTitle": self.linked_goal.title if self.linked_goal else None,
            "isEncrypted": bool(self.is_encrypted),
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
        }


class WisdomQuote(db.Model):
    __tablename__ = "wisdom_quotes"

    id = db.Column(db.Integer, primary_key=True)
    sanskrit = db.Column(db.Text, nullable=False)
    transliteration = db.Column(db.Text, nullable=False)
    meaning = db.Column(db.Text, nullable=False)
    source = db.Column(db.String(120), nullable=False, default="Subhashita")
    pillar = db.Column(db.String(20), nullable=False, default="dharma")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "sanskrit": self.sanskrit,
            "transliteration": self.transliteration,
            "meaning": self.meaning,
            "source": self.source,
            "pillar": self.pillar,
            "isActive": self.is_active,
        }


class GoalTemplate(db.Model):
    __tablename__ = "goal_templates"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    subtitle = db.Column(db.String(240), nullable=False, default="")
    description = db.Column(db.Text, nullable=False, default="")
    intention = db.Column(db.Text, nullable=False, default="")
    pillar = db.Column(db.String(20), nullable=False, default="dharma")
    category = db.Column(db.String(40), nullable=False, default="personal")
    priority = db.Column(db.String(20), nullable=False, default="high")
    duration_days = db.Column(db.Integer, nullable=False, default=90)
    milestones_json = db.Column(db.Text, nullable=False, default="[]")
    featured = db.Column(db.Boolean, nullable=False, default=True)
    slug = db.Column(db.String(100), unique=True, nullable=True, index=True)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    author_name = db.Column(db.String(120), nullable=False, default="Sankalp Curated", server_default="Sankalp Curated")
    is_public = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())
    adopt_count = db.Column(db.Integer, nullable=False, default=0, server_default="0")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    def to_dict(self):
        import json

        try:
            ms = json.loads(self.milestones_json or "[]")
        except Exception:
            ms = []
        return {
            "id": self.id,
            "slug": self.slug,
            "title": self.title,
            "subtitle": self.subtitle,
            "description": self.description,
            "intention": self.intention,
            "pillar": self.pillar,
            "category": self.category,
            "priority": self.priority,
            "durationDays": self.duration_days,
            "milestones": ms,
            "featured": self.featured,
            "authorId": self.author_id,
            "authorName": self.author_name or "Sankalp Curated",
            "isPublic": bool(self.is_public),
            "adoptCount": int(self.adopt_count or 0),
        }


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    kind = db.Column(db.String(30), nullable=False, default="info")  # info|success|warning|wisdom
    read = db.Column(db.Boolean, nullable=False, default=False)
    dedupe_key = db.Column(db.String(120), nullable=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "message": self.message,
            "kind": self.kind,
            "read": self.read,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_email = db.Column(db.String(180), nullable=False, default="system")
    action = db.Column(db.String(80), nullable=False, index=True)
    details = db.Column(db.Text, nullable=False, default="")
    level = db.Column(db.String(20), nullable=False, default="info")  # info|success|warning|admin
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "userId": self.user_id,
            "actorEmail": self.actor_email,
            "action": self.action,
            "details": self.details,
            "level": self.level,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class ExportJob(db.Model):
    __tablename__ = "export_jobs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    celery_task_id = db.Column(db.String(120), nullable=True)
    job_type = db.Column(db.String(40), nullable=False, default="goals_csv")
    status = db.Column(db.String(20), nullable=False, default="pending")  # pending|completed|failed
    file_path = db.Column(db.String(300), nullable=True)
    csv_content = db.Column(db.Text, nullable=True)
    rows_count = db.Column(db.Integer, nullable=False, default=0)
    message = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "celeryTaskId": self.celery_task_id,
            "jobType": self.job_type,
            "status": self.status,
            "rowsCount": self.rows_count,
            "message": self.message,
            "downloadReady": self.status == "completed" and (bool(self.csv_content) or bool(self.file_path)),
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "completedAt": self.completed_at.isoformat() if self.completed_at else None,
        }


class RevokedToken(db.Model):
    __tablename__ = "revoked_tokens"

    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(64), unique=True, nullable=False, index=True)
    token_type = db.Column(db.String(20), nullable=False, default="access")
    revoked_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=True)


class ActionToken(db.Model):
    """Hashed single-use tokens for password reset and email verification."""

    __tablename__ = "action_tokens"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    token_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    purpose = db.Column(db.String(30), nullable=False)  # 'password_reset' | 'email_verify'
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    used_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class FocusSession(db.Model):
    """Completed Dhyana Focus Timer blocks persisted for stats, XP, and Weekly Samiksha."""

    __tablename__ = "focus_sessions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    goal_id = db.Column(db.Integer, db.ForeignKey("goals.id", ondelete="SET NULL"), nullable=True)
    habit_id = db.Column(db.Integer, db.ForeignKey("habits.id", ondelete="SET NULL"), nullable=True)
    label = db.Column(db.String(180), nullable=False, default="Dhyana Focus Session")
    duration_minutes = db.Column(db.Integer, nullable=False, default=25)
    session_date = db.Column(db.String(20), nullable=False, index=True)  # YYYY-MM-DD in user's tz
    completed_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "goalId": self.goal_id,
            "habitId": self.habit_id,
            "label": self.label,
            "durationMinutes": int(self.duration_minutes or 0),
            "sessionDate": self.session_date,
            "completedAt": self.completed_at.isoformat() if self.completed_at else None,
        }


class Challenge(db.Model):
    """Curated 21 / 30 / 40 / 108-day Vrata community challenges."""

    __tablename__ = "challenges"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), unique=True, nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    devanagari = db.Column(db.String(120), nullable=False, default="")
    description = db.Column(db.Text, nullable=False, default="")
    pillar = db.Column(db.String(20), nullable=False, default="dharma")
    duration_days = db.Column(db.Integer, nullable=False, default=21)
    daily_ritual_title = db.Column(db.String(160), nullable=False)
    featured = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    participants = db.relationship(
        "ChallengeParticipant",
        backref="challenge",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    def to_dict(self, participants_count: int = 0):
        return {
            "id": self.id,
            "slug": self.slug,
            "title": self.title,
            "devanagari": self.devanagari,
            "description": self.description,
            "pillar": self.pillar,
            "durationDays": int(self.duration_days),
            "dailyRitualTitle": self.daily_ritual_title,
            "featured": bool(self.featured),
            "participantsCount": int(participants_count),
        }


class ChallengeParticipant(db.Model):
    """Tracks an aspirant's enrollment and linked Sadhana habit inside a Vrata challenge."""

    __tablename__ = "challenge_participants"
    __table_args__ = (db.UniqueConstraint("challenge_id", "user_id", name="uq_challenge_user"),)

    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(
        db.Integer, db.ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    habit_id = db.Column(db.Integer, db.ForeignKey("habits.id", ondelete="SET NULL"), nullable=True)
    start_date = db.Column(db.String(20), nullable=False)  # YYYY-MM-DD in user's tz
    joined_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    habit = db.relationship("Habit", foreign_keys=[habit_id])


class SanghaCircle(db.Model):
    """Small private accountability circle joined via an 8-character invite code."""

    __tablename__ = "sangha_circles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    invite_code = db.Column(db.String(16), unique=True, nullable=False, index=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    members = db.relationship(
        "SanghaMember",
        backref="circle",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )


class SanghaMember(db.Model):
    """Membership linking a user to a SanghaCircle."""

    __tablename__ = "sangha_members"
    __table_args__ = (db.UniqueConstraint("circle_id", "user_id", name="uq_sangha_circle_user"),)

    id = db.Column(db.Integer, primary_key=True)
    circle_id = db.Column(
        db.Integer, db.ForeignKey("sangha_circles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    joined_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    user = db.relationship("User", foreign_keys=[user_id])


class FocusPresence(db.Model):
    """Lightweight camera-free co-focus room presence heartbeat (Dhyana Sabha)."""

    __tablename__ = "focus_presence"
    __table_args__ = (db.UniqueConstraint("room_slug", "user_id", name="uq_focus_room_user"),)

    id = db.Column(db.Integer, primary_key=True)
    room_slug = db.Column(db.String(60), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    display_name = db.Column(db.String(80), nullable=False, default="Aspirant")
    pillar = db.Column(db.String(20), nullable=False, default="artha")
    status_note = db.Column(db.String(100), nullable=False, default="Deep Focus")
    ends_at = db.Column(db.DateTime(timezone=True), nullable=True)
    last_seen_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class PushSubscription(db.Model):
    """Browser Web Push (VAPID) subscription for smart PWA reminders."""

    __tablename__ = "push_subscriptions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    endpoint = db.Column(db.String(500), unique=True, nullable=False)
    p256dh = db.Column(db.String(256), nullable=False, default="")
    auth = db.Column(db.String(128), nullable=False, default="")
    user_agent = db.Column(db.String(200), nullable=False, default="")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class ApiToken(db.Model):
    """Hashed Personal Access Token (PAT) for Notion, Obsidian, Raycast, and VS Code."""

    __tablename__ = "api_tokens"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    token_prefix = db.Column(db.String(20), nullable=False)
    token_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    last_used_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "prefix": self.token_prefix,
            "lastUsedAt": self.last_used_at.isoformat() if self.last_used_at else None,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class BlueprintReport(db.Model):
    """Community moderation report against a public creator blueprint."""

    __tablename__ = "blueprint_reports"

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey("goal_templates.id", ondelete="CASCADE"), nullable=False, index=True)
    reporter_id = db.Column(db.Integer, nullable=True)
    reason = db.Column(db.String(240), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="open", server_default="open", index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    template = db.relationship("GoalTemplate", foreign_keys=[template_id])

    def to_dict(self):
        return {
            "id": self.id,
            "templateId": self.template_id,
            "templateTitle": self.template.title if self.template else "Deleted",
            "templateSlug": self.template.slug if self.template else None,
            "reporterId": self.reporter_id,
            "reason": self.reason,
            "status": self.status,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class RoomReaction(db.Model):
    """Ephemeral silent encouragement reactions broadcast inside Dhyana Sabha rooms."""

    __tablename__ = "room_reactions"

    id = db.Column(db.Integer, primary_key=True)
    room_slug = db.Column(db.String(60), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    display_name = db.Column(db.String(60), nullable=False, default="Aspirant")
    glyph = db.Column(db.String(16), nullable=False, default="🙏")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "roomSlug": self.room_slug,
            "displayName": self.display_name,
            "glyph": self.glyph,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class Subscription(db.Model):
    """Tracks Razorpay/Stripe checkout orders and active Supporter subscriptions."""

    __tablename__ = "subscriptions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    plan_code = db.Column(db.String(40), nullable=False)
    provider = db.Column(db.String(20), nullable=False)  # 'razorpay' | 'stripe'
    provider_order_id = db.Column(db.String(120), nullable=False, index=True)
    provider_payment_id = db.Column(db.String(120), nullable=True)
    currency = db.Column(db.String(8), nullable=False, default="INR")
    amount_minor = db.Column(db.Integer, nullable=False, default=0)
    interval = db.Column(db.String(16), nullable=False, default="month")
    status = db.Column(db.String(24), nullable=False, default="pending", index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    activated_at = db.Column(db.DateTime(timezone=True), nullable=True)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "planCode": self.plan_code,
            "provider": self.provider,
            "orderId": self.provider_order_id,
            "currency": self.currency,
            "amountMinor": int(self.amount_minor or 0),
            "interval": self.interval,
            "status": self.status,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "activatedAt": self.activated_at.isoformat() if self.activated_at else None,
            "expiresAt": self.expires_at.isoformat() if self.expires_at else None,
        }


class CohortProgram(db.Model):
    """Guided multi-day Gurukul accountability cohort hosted by mentors or Sankalp."""

    __tablename__ = "cohort_programs"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(100), unique=True, nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    pillar = db.Column(db.String(20), nullable=False, default="dharma")
    duration_days = db.Column(db.Integer, nullable=False, default=21)
    price_inr = db.Column(db.Integer, nullable=False, default=0)
    price_usd = db.Column(db.Integer, nullable=False, default=0)
    creator_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    creator_name = db.Column(db.String(120), nullable=False, default="Sankalp Curated")
    schedule_note = db.Column(db.String(120), nullable=False, default="Self-paced + Weekly Sabha")
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    enrollments = db.relationship(
        "CohortEnrollment", backref="cohort", lazy="dynamic", cascade="all, delete-orphan"
    )

    def to_dict(self, enrolled_count: int = 0):
        return {
            "id": self.id,
            "slug": self.slug,
            "title": self.title,
            "description": self.description,
            "pillar": self.pillar,
            "durationDays": int(self.duration_days or 21),
            "priceINR": int(self.price_inr or 0),
            "priceUSD": int(self.price_usd or 0),
            "creatorId": self.creator_id,
            "creatorName": self.creator_name,
            "scheduleNote": self.schedule_note,
            "enrolledCount": int(enrolled_count),
            "isActive": bool(self.is_active),
        }


class CohortEnrollment(db.Model):
    """Links an aspirant to a Gurukul cohort program."""

    __tablename__ = "cohort_enrollments"
    __table_args__ = (db.UniqueConstraint("cohort_id", "user_id", name="uq_cohort_user"),)

    id = db.Column(db.Integer, primary_key=True)
    cohort_id = db.Column(
        db.Integer, db.ForeignKey("cohort_programs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status = db.Column(db.String(20), nullable=False, default="active")
    enrolled_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class Organization(db.Model):
    """Privacy-first B2B Campus or Workplace Sangha workspace."""

    __tablename__ = "organizations"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(140), nullable=False)
    org_type = db.Column(db.String(24), nullable=False, default="campus")  # campus|workplace|community
    invite_code = db.Column(db.String(24), unique=True, nullable=False, index=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    members = db.relationship(
        "OrganizationMember", backref="organization", lazy="dynamic", cascade="all, delete-orphan"
    )

    def to_dict(self, member_count: int = 0):
        return {
            "id": self.id,
            "name": self.name,
            "orgType": self.org_type,
            "inviteCode": self.invite_code,
            "ownerId": self.owner_id,
            "memberCount": int(member_count),
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }


class OrganizationMember(db.Model):
    """Membership linking a user to a Campus/Workplace organization."""

    __tablename__ = "organization_members"
    __table_args__ = (db.UniqueConstraint("org_id", "user_id", name="uq_org_user"),)

    id = db.Column(db.Integer, primary_key=True)
    org_id = db.Column(
        db.Integer, db.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role = db.Column(db.String(20), nullable=False, default="member")  # owner|admin|member
    joined_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class FunnelEvent(db.Model):
    """Zero-PII cookieless aggregate funnel counter (no user_id, email, or IP)."""

    __tablename__ = "funnel_events"

    id = db.Column(db.Integer, primary_key=True)
    event_name = db.Column(db.String(40), nullable=False, index=True)
    meta_json = db.Column(db.Text, nullable=False, default="{}")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)



