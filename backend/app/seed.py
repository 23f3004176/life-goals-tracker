import json
from datetime import date, timedelta
from .extensions import db
from .models import (
    User,
    Goal,
    Milestone,
    Habit,
    HabitLog,
    JournalEntry,
    WisdomQuote,
    GoalTemplate,
    Notification,
    ActivityLog,
    Challenge,
)


def _d(offset_days: int) -> str:
    return (date.today() + timedelta(days=offset_days)).isoformat()


from sqlalchemy.exc import IntegrityError

DEFAULT_CHALLENGES = [
    {
        "slug": "brahma-muhurta-21",
        "title": "21-Day Brahma Muhurta",
        "devanagari": "ब्रह्म मुहूर्त व्रत",
        "description": "Greet the dawn with intention before the world wakes. Build calm mental clarity and unhurried morning ownership.",
        "pillar": "dharma",
        "duration_days": 21,
        "daily_ritual_title": "Wake before sunrise & drink warm water",
    },
    {
        "slug": "phone-free-mornings-30",
        "title": "30-Day Phone-Free Mornings",
        "devanagari": "मौन प्रभात",
        "description": "Protect your first 45 minutes from feeds, alerts, and reactive noise. Start each day as the author of your attention.",
        "pillar": "kama",
        "duration_days": 30,
        "daily_ritual_title": "First 45 minutes completely phone-free",
    },
    {
        "slug": "daily-swadhyaya-40",
        "title": "40-Day Daily Swadhyaya",
        "devanagari": "स्वाध्याय साधना",
        "description": "Read or reflect for 15 mindful minutes every day to deepen wisdom, self-awareness, and emotional steadiness.",
        "pillar": "moksha",
        "duration_days": 40,
        "daily_ritual_title": "15 min Swadhyaya reading or reflection",
    },
    {
        "slug": "craft-and-coding-108",
        "title": "108-Day Craft & Deep Work",
        "devanagari": "एक सौ आठ दिन तपस्या",
        "description": "A complete Mandala of focused craft. Commit one distraction-free deep-work block daily toward your life's finest work.",
        "pillar": "artha",
        "duration_days": 108,
        "daily_ritual_title": "45 min uninterrupted deep craft block",
    },
    {
        "slug": "new-year-2027-reset-21",
        "title": "New Year 2027 Calm Reset",
        "devanagari": "नववर्ष संकल्प २०२७",
        "description": "Begin 2027 gently with clarity over hustle. Show up for one tiny grounding ritual every morning for 21 days.",
        "pillar": "dharma",
        "duration_days": 21,
        "daily_ritual_title": "Write 1 top intention before opening feeds",
    },
    {
        "slug": "navratri-discipline-9",
        "title": "Navratri 9-Day Discipline",
        "devanagari": "नवरात्रि साधना",
        "description": "Nine sacred days of sattvik focus, early sleep, mindful meals, and quiet evening reflection.",
        "pillar": "moksha",
        "duration_days": 9,
        "daily_ritual_title": "10 min evening stillness & gratitude",
    },
    {
        "slug": "exam-countdown-100",
        "title": "100-Day Exam Mastery",
        "devanagari": "एकाग्रता शतक",
        "description": "Designed for UPSC, JEE, NEET, GATE & university aspirants building steady, anxiety-free recall daily.",
        "pillar": "artha",
        "duration_days": 100,
        "daily_ritual_title": "60 min timed active recall block",
    },
]


def ensure_default_challenges():
    """Idempotently ensure curated Vrata challenges exist (safe on already-seeded DBs)."""
    existing_slugs = {c.slug for c in Challenge.query.all()}
    added = False
    for item in DEFAULT_CHALLENGES:
        if item["slug"] not in existing_slugs:
            db.session.add(
                Challenge(
                    slug=item["slug"],
                    title=item["title"],
                    devanagari=item["devanagari"],
                    description=item["description"],
                    pillar=item["pillar"],
                    duration_days=item["duration_days"],
                    daily_ritual_title=item["daily_ritual_title"],
                    featured=True,
                )
            )
            added = True
    if added:
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()


def seed_database():
    """Idempotent rich heritage seed data (safe under multi-worker startup)."""
    ensure_default_challenges()
    if User.query.first() is not None:
        return
    try:
        _seed_database_inner()
    except IntegrityError:
        db.session.rollback()


def _seed_database_inner():

    # 1. Authentic Sanskrit Subhashitas & Classical Wisdom
    quotes = [
        (
            "उद्यमेन हि सिध्यन्ति कार्याणि न मनोरथैः । न हि सुप्तस्य सिंहस्य प्रविशन्ति मुखे मृगाः ॥",
            "Udyamena hi sidhyanti karyani na manorathaih; na hi suptasya simhasya pravishanti mukhe mrigah.",
            "Through sincere effort alone are noble tasks accomplished, not by mere wishing; even a sleeping lion does not find deer walking into its mouth.",
            "Hitopadesha",
            "artha",
        ),
        (
            "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन । मा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि ॥",
            "Karmanye vadhikaraste ma phaleshu kadachana; ma karma-phala-hetur bhur ma te sango 'stv akarmani.",
            "You have a right to dedicated action alone, never to its fruits. Let not the reward be your motive, nor be attached to inaction.",
            "Bhagavad Gita 2.47",
            "dharma",
        ),
        (
            "विद्या ददाति विनयं विनयाद्याति पात्रताम् । पात्रत्वाद्धनमाप्नोति धनाद्धर्मं ततः सुखम् ॥",
            "Vidya dadati vinayam, vinayad yati patratam; patratvad dhanam apnoti, dhanad dharmam tatah sukham.",
            "Knowledge bestows humility; humility yields worthiness; worthiness brings prosperity; prosperity enables righteousness, and from it arises lasting joy.",
            "Hitopadesha",
            "dharma",
        ),
        (
            "न चोरहार्यं न च राजहार्यं न भ्रातृभाज्यं न च भारकारि । व्यये कृते वर्धत एव नित्यं विद्याधनं सर्वधनप्रधानम् ॥",
            "Na chora-haryam na cha raja-haryam, na bhratri-bhajyam na cha bhara-kari; vyaye krite vardhata eva nityam, vidya-dhanam sarva-dhana-pradhanam.",
            "Neither thieves nor kings can take it, nor brothers divide it, nor is it heavy to carry. Spent generously, it ever grows — wisdom is the greatest wealth.",
            "Subhashita Ratna Bhandagara",
            "moksha",
        ),
        (
            "उत्तिष्ठत जाग्रत प्राप्य वरान्निबोधत ।",
            "Uttishthata jagrata prapya varan nibodhata.",
            "Arise, awake, and stop not until the highest goal is realized.",
            "Katha Upanishad",
            "moksha",
        ),
        (
            "शरीरमाद्यं खलु धर्मसाधनम् ।",
            "Shariram adyam khalu dharma-sadhanam.",
            "A healthy, disciplined body is indeed the very first instrument for fulfilling one's life purpose.",
            "Kalidasa, Kumarasambhava",
            "kama",
        ),
        (
            "क्षणशः कणशश्चैव विद्यामर्थं च साधयेत् ।",
            "Kshanashah kanashash chaiva vidyam artham cha sadhayet.",
            "Moment by moment, gain wisdom; grain by grain, build prosperity.",
            "Chanakya Niti",
            "artha",
        ),
        (
            "सत्यं वद धर्मं चर । स्वाध्यायान्मा प्रमदः ।",
            "Satyam vada, dharmam chara. Swadhyayyan ma pramadah.",
            "Speak the truth, walk the path of righteousness, and never neglect your daily self-study and reflection.",
            "Taittiriya Upanishad",
            "moksha",
        ),
    ]
    for s, t, m, src, pillar in quotes:
        db.session.add(
            WisdomQuote(sanskrit=s, transliteration=t, meaning=m, source=src, pillar=pillar)
        )

    # 2. Curated Sankalp Blueprints (Goal Templates)
    templates = [
        {
            "title": "Crack Competitive Examination (UPSC / GATE / CAT)",
            "subtitle": "Structured 6-month tapasya plan with revision cycles & mock tests",
            "description": "Build unshakeable conceptual mastery across syllabus modules, daily current affairs notes, and disciplined mock-test analysis.",
            "intention": "Serve society with competence, integrity, and quiet confidence.",
            "pillar": "dharma",
            "category": "education",
            "priority": "high",
            "duration_days": 180,
            "milestones": [
                "Map complete syllabus and daily 6-hour study block",
                "Finish foundation books and concise handwritten notes",
                "Complete 20 topic-wise practice quizzes",
                "Attempt 10 full-length timed mock examinations",
                "Conduct final 3-pass active recall revision",
            ],
        },
        {
            "title": "Master Full-Stack Engineering & Architecture",
            "subtitle": "Build real production systems with Vue, Python, Flask & Redis",
            "description": "Go from fundamentals to shipping resilient distributed web applications with clean APIs, caching, background jobs, and automated tests.",
            "intention": "Craft dignified, dependable software that uplifts real people.",
            "pillar": "artha",
            "category": "career",
            "priority": "high",
            "duration_days": 120,
            "milestones": [
                "Design relational data model & REST API contracts",
                "Build modular Flask backend with JWT & RBAC",
                "Integrate Redis caching & Celery async task queues",
                "Craft responsive, accessible Vue 3 frontend",
                "Write automated pytest suite & Dockerize for launch",
            ],
        },
        {
            "title": "40-Day Mandala of Yoga & Sattvic Fitness",
            "subtitle": "Cultivate vitality, breath control, and grounded morning rhythm",
            "description": "Complete forty consecutive mornings of Surya Namaskar, Pranayama, mobility work, and mindful home-cooked nourishment.",
            "intention": "Honor the body as the sacred vessel for a focused mind.",
            "pillar": "kama",
            "category": "health",
            "priority": "high",
            "duration_days": 40,
            "milestones": [
                "Complete Day 7: Establish consistent 6 AM wake-up",
                "Work up to 12 mindful rounds of Surya Namaskar",
                "Practice 10 min Nadi Shodhana pranayama daily",
                "Reach Day 21: Notice improved posture & energy",
                "Complete Day 40 reflection & lock next cycle",
            ],
        },
        {
            "title": "Build a 6-Month Emergency Prosperity Reserve",
            "subtitle": "Mindful saving rooted in ancient Arthashastra prudence",
            "description": "Track essential monthly expenses, automate savings right after income arrives, and park funds safely in liquid reserves.",
            "intention": "Create serene financial resilience for family and dharma.",
            "pillar": "artha",
            "category": "financial",
            "priority": "high",
            "duration_days": 180,
            "milestones": [
                "Audit 90 days of expenses & define bare-minimum baseline",
                "Open a dedicated liquid reserve account",
                "Automate 25% monthly savings transfer",
                "Reach 3-month cushion milestone",
                "Complete full 6-month reserve & celebrate modestly",
            ],
        },
        {
            "title": "Study 12 Timeless Books This Year",
            "subtitle": "One thoughtful book per month with written Swadhyaya notes",
            "description": "Blend classic Indian philosophy, biography, science, and craft literature while distilling actionable lessons after every chapter.",
            "intention": "Keep the intellect sharp, humble, and perpetually curious.",
            "pillar": "moksha",
            "category": "personal",
            "priority": "medium",
            "duration_days": 365,
            "milestones": [
                "Curate balanced 12-book reading list",
                "Finish Books 1–3 with chapter summaries",
                "Finish Books 4–6 & share insights with a friend",
                "Finish Books 7–9 & apply 3 core lessons",
                "Complete Books 10–12 & annual synthesis note",
            ],
        },
        {
            "title": "Deepen Family Bonds & Seva Ritual",
            "subtitle": "Presence, gratitude calls, and monthly community service",
            "description": "Dedicate uninterrupted screen-free evenings with loved ones, reconnect with elders, and contribute one morning monthly to seva.",
            "intention": "True wealth shines brightest in warm, grateful relationships.",
            "pillar": "kama",
            "category": "relationships",
            "priority": "medium",
            "duration_days": 90,
            "milestones": [
                "Schedule weekly phone call with parents & grandparents",
                "Host one heartfelt screen-free family dinner",
                "Write three handwritten notes of gratitude",
                "Volunteer one morning with a local community kitchen",
            ],
        },
        {
            "title": "Establish 21-Day Meditation & Silence Practice",
            "subtitle": "Unwavering mental clarity through daily Dhyana",
            "description": "Sit quietly for 15 minutes every morning before touching any screen, observing breath and journaling key realizations.",
            "intention": "Cultivate inner stillness amid a fast-moving world.",
            "pillar": "moksha",
            "category": "spiritual",
            "priority": "high",
            "duration_days": 21,
            "milestones": [
                "Prepare a clean, quiet corner with mat & lamp",
                "Complete first 7 days at 10 minutes each",
                "Extend gently to 15 minutes for Days 8–14",
                "Complete Day 21 & record personal transformation",
            ],
        },
        {
            "title": "Learn Classical Raga / Creative Craft Mastery",
            "subtitle": "Daily riyaz to blossom artistic expression",
            "description": "Practice fundamentals (alankars, taal, or core craft drills) 30 minutes daily and perform a humble milestone piece for loved ones.",
            "intention": "Nourish joy, beauty, and discipline through creative devotion.",
            "pillar": "kama",
            "category": "creative",
            "priority": "medium",
            "duration_days": 90,
            "milestones": [
                "Choose mentor, curriculum, and daily riyaz slot",
                "Practice foundational drills for 14 straight days",
                "Record a short Day-30 baseline clip",
                "Master one complete classical composition / piece",
                "Share performance or showcase with family",
            ],
        },
    ]
    for tpl in templates:
        db.session.add(
            GoalTemplate(
                title=tpl["title"],
                subtitle=tpl["subtitle"],
                description=tpl["description"],
                intention=tpl["intention"],
                pillar=tpl["pillar"],
                category=tpl["category"],
                priority=tpl["priority"],
                duration_days=tpl["duration_days"],
                milestones_json=json.dumps(tpl["milestones"]),
                featured=True,
            )
        )

    # 3. Users: Demo Admin, Demo Aspirant, and realistic community aspirants
    admin = User(
        name="Acharya Vikramaditya",
        email="admin@sankalp.in",
        role="admin",
        status="active",
        email_verified=True,
        title="Sabha Administrator",
        motto="Stewardship with clarity, fairness, and grace.",
        daily_focus_time="05:00 AM (Brahma Muhurta)",
    )
    admin.set_password("Admin@123")

    aarav = User(
        name="Aarav Deshmukh",
        email="aarav@sankalp.in",
        role="user",
        status="active",
        email_verified=True,
        title="Lifelong Learner & Engineer",
        motto="Small disciplined steps every dawn outlast bursts of intensity.",
        daily_focus_time="05:45 AM (Sunrise)",
    )
    aarav.set_password("Aspirant@123")

    ananya = User(
        name="Ananya Iyer",
        email="ananya@sankalp.in",
        role="user",
        status="active",
        email_verified=True,
        title="Civil Services Aspirant",
        motto="Satyam eva jayate — consistency is my quiet strength.",
    )
    ananya.set_password("Aspirant@123")

    rohan = User(
        name="Rohan Kulkarni",
        email="rohan@sankalp.in",
        role="user",
        status="active",
        email_verified=True,
        title="Classical Flautist & Architect",
        motto="Craft is meditation made visible.",
    )
    rohan.set_password("Aspirant@123")

    meera = User(
        name="Meera Nair",
        email="meera@sankalp.in",
        role="user",
        status="active",
        email_verified=True,
        title="Physician & Marathoner",
        motto="Compassion in work, endurance in spirit.",
    )
    meera.set_password("Aspirant@123")

    db.session.add_all([admin, aarav, ananya, rohan, meera])
    db.session.flush()

    # 4. Rich Goals for Demo Aspirant (Aarav)
    aarav_goals = [
        {
            "title": "Launch Open-Source Heritage Productivity Platform",
            "description": "Architect, test, and ship a resilient full-stack app using Vue 3, Python Flask, Redis caching, and Celery background jobs.",
            "intention": "Help thousands of aspirants turn sincere resolutions into calm, steady progress.",
            "pillar": "artha",
            "category": "career",
            "priority": "high",
            "status": "in_progress",
            "target_date": _d(28),
            "tags": "vue,flask,redis,celery,impact",
            "notes": "Focus on effortless UX and crisp heritage visual storytelling.",
            "milestones": [
                ("Design relational SQLAlchemy schema & Purushartha model", True),
                ("Build Flask JWT auth & RBAC endpoints", True),
                ("Integrate Redis caching & Celery async CSV exports", True),
                ("Design Royal Parchment Vue 3 interface", False),
                ("Run pytest suite & publish Docker Compose docs", False),
            ],
        },
        {
            "title": "Complete 108 Mornings of Surya Namaskar & Pranayama",
            "description": "Rise before sunrise to build cardiovascular stamina, spinal flexibility, and calm breath awareness.",
            "intention": "Keep energy radiant and mind composed through demanding seasons.",
            "pillar": "kama",
            "category": "health",
            "priority": "high",
            "status": "in_progress",
            "target_date": _d(52),
            "tags": "yoga,prana,sunrise,vitality",
            "notes": "Currently averaging 12 rounds smoothly with steady breathing.",
            "milestones": [
                ("Complete first 21 days consistently", True),
                ("Increase to 12 mindful rounds per morning", True),
                ("Reach 54-day halfway Sankalp milestone", False),
                ("Complete full 108-day Mandala celebration", False),
            ],
        },
        {
            "title": "Read Bhagavad Gita & Distill Practical Leadership Notes",
            "description": "Study two chapters each week with Sanskrit commentary and write personal reflections in Swadhyaya.",
            "intention": "Anchor decisions in equanimity, clarity, and selfless service.",
            "pillar": "moksha",
            "category": "spiritual",
            "priority": "medium",
            "status": "in_progress",
            "target_date": _d(75),
            "tags": "gita,wisdom,swadhyaya,equanimity",
            "notes": "Chapter 2 & Chapter 6 verses have been deeply grounding.",
            "milestones": [
                ("Study Chapters 1–4 (Karma Yoga foundations)", True),
                ("Study Chapters 5–9 (Dhyana & focus)", False),
                ("Study Chapters 10–14 (Virtues & balance)", False),
                ("Compile 1-page personal Dharma manifesto", False),
            ],
        },
        {
            "title": "Build 6-Month Family Emergency Prosperity Fund",
            "description": "Maintain disciplined monthly allocation to liquid reserves so family decisions remain free of financial anxiety.",
            "intention": "Honor responsibility as a householder with foresight and serenity.",
            "pillar": "artha",
            "category": "financial",
            "priority": "high",
            "status": "in_progress",
            "target_date": _d(110),
            "tags": "savings,arthashastra,peace",
            "notes": "Automated SIP scheduled on the 2nd of each month.",
            "milestones": [
                ("Audit monthly essentials & set target corpus", True),
                ("Reach 2-month liquidity milestone", True),
                ("Reach 4-month liquidity milestone", False),
                ("Complete full 6-month reserve goal", False),
            ],
        },
        {
            "title": "Mentor 5 Junior Developers in Clean Backend Design",
            "description": "Host biweekly code-review circles sharing REST architecture, testing discipline, and career guidance.",
            "intention": "Give back freely what elders and teachers patiently taught me.",
            "pillar": "dharma",
            "category": "relationships",
            "priority": "medium",
            "status": "completed",
            "target_date": _d(-5),
            "tags": "seva,mentorship,community",
            "notes": "All 5 mentees shipped portfolio APIs with automated tests!",
            "milestones": [
                ("Outline 4-session backend craftsmanship syllabus", True),
                ("Review pull requests with constructive kindness", True),
                ("Celebrate final demo day with cohort", True),
            ],
        },
        {
            "title": "Learn Raag Yaman Basics on Bansuri",
            "description": "Practice evening sargam alankars for 25 minutes daily to reconnect with classical Indian melody.",
            "intention": "Invite beauty, breath mastery, and unhurried joy into each evening.",
            "pillar": "kama",
            "category": "creative",
            "priority": "low",
            "status": "active",
            "target_date": _d(95),
            "tags": "music,bansuri,riyaz",
            "notes": "Focused on smooth note transitions between Pa and Ni.",
            "milestones": [
                ("Master clear tone on lower octave Sa to Pa", False),
                ("Play Raag Yaman aroha-avaroha evenly", False),
                ("Record 2-minute evening piece for family", False),
            ],
        },
        {
            "title": "Organize Digital Archive & Paper-Free Home Office",
            "description": "Sort important family documents, declutter desk space, and create a minimal weekly review ritual.",
            "intention": "Outer order nurtures quiet focus and unburdened attention.",
            "pillar": "dharma",
            "category": "personal",
            "priority": "low",
            "status": "active",
            "target_date": _d(-2),  # gently overdue so Celery sweep & UI highlights shine
            "tags": "clarity,minimalism,space",
            "notes": "Just need to label two final physical folders.",
            "milestones": [
                ("Backup critical records securely", True),
                ("Clear study desk to essentials only", False),
            ],
        },
    ]

    created_aarav_goals = []
    for gd in aarav_goals:
        g = Goal(
            user_id=aarav.id,
            title=gd["title"],
            description=gd["description"],
            intention=gd["intention"],
            pillar=gd["pillar"],
            category=gd["category"],
            priority=gd["priority"],
            status=gd["status"],
            target_date=gd["target_date"],
            tags=gd["tags"],
            notes=gd["notes"],
        )
        db.session.add(g)
        db.session.flush()
        for idx, (m_title, m_done) in enumerate(gd["milestones"]):
            db.session.add(
                Milestone(
                    goal_id=g.id,
                    title=m_title,
                    completed=m_done,
                    position=idx,
                )
            )
        db.session.flush()
        db.session.refresh(g)
        g.recalc_progress_from_milestones()
        created_aarav_goals.append(g)

    # Community goals for Admin Sabha analytics
    community_goals = [
        (ananya.id, "Master Indian Polity & Governance Notes", "dharma", "education", "high", "in_progress", 68, _d(40)),
        (ananya.id, "Complete 25 Mains Answer-Writing Drills", "dharma", "education", "high", "completed", 100, _d(-10)),
        (rohan.id, "Design Sustainable Bamboo Pavilion Concept", "artha", "creative", "high", "in_progress", 55, _d(60)),
        (rohan.id, "Perform Evening Flute Recital at Community Sabha", "kama", "creative", "medium", "completed", 100, _d(-3)),
        (meera.id, "Run Bengaluru Heritage Half Marathon", "kama", "health", "high", "in_progress", 72, _d(35)),
        (meera.id, "Publish Preventive Cardiology Pamphlet in 3 Languages", "dharma", "career", "medium", "active", 30, _d(80)),
    ]
    for uid, title, pillar, cat, prio, status, prog, tdate in community_goals:
        db.session.add(
            Goal(
                user_id=uid,
                title=title,
                description="Community aspirant Sankalp contributing to balanced growth.",
                intention="Steady dedicated effort toward meaningful mastery.",
                pillar=pillar,
                category=cat,
                priority=prio,
                status=status,
                progress=prog,
                target_date=tdate,
            )
        )

    # 5. Daily Sadhana Habits for Aarav
    habits_data = [
        ("Wake before sunrise", "Brahma Muhurta", "dharma", "Morning", [0, -1, -2, -3, -4, -5], "Sit upright & take 3 calm breaths", "When my alarm rings"),
        ("20 min Surya Namaskar & Pranayama", "Prana Sadhana", "kama", "Morning", [0, -1, -2, -3, -4, -6], "2 min stretch & 5 deep breaths", "After brushing teeth"),
        ("90 min Deep Craft Work (No Distractions)", "Ekagrata", "artha", "Morning", [0, -1, -2, -4, -5], "5 min single-task focus sprint", "After morning tea"),
        ("Read 20 pages of timeless wisdom", "Swadhyaya", "moksha", "Evening", [0, -1, -3, -4, -5, -6], "Read 1 calm page", "After evening dinner"),
        ("10 min Evening Gratitude & Reflection", "Kritajnata", "moksha", "Night", [0, -1, -2, -3, -5], "Write 1 line of gratitude", "Before plugging in phone"),
    ]
    for title, sk, pillar, tod, offsets, micro, cue in habits_data:
        h = Habit(
            user_id=aarav.id,
            title=title,
            sanskrit_name=sk,
            pillar=pillar,
            time_of_day=tod,
            target_per_week=7,
            micro_version=micro,
            stack_trigger=cue,
        )
        db.session.add(h)
        db.session.flush()
        for off in offsets:
            db.session.add(HabitLog(habit_id=h.id, log_date=_d(off), completed=True))

    # 6. Swadhyaya Journal Entries for Aarav
    journal_data = [
        (
            _d(0),
            "Clarity arrives when we slow down before dawn",
            "calm",
            "Grateful for quiet mornings, supportive family, and meaningful work to build.",
            "Finished backend Redis & Celery integration cleanly; completed 12 Surya Namaskar rounds.",
            "Break large ambitions into peaceful single-day milestones so progress feels joyful, never frantic.",
            created_aarav_goals[0].id if created_aarav_goals else None,
        ),
        (
            _d(-2),
            "Reflections on Gita Chapter 2 & Steady Focus",
            "grateful",
            "Thankful for mentors who modeled humility and patience throughout their craft.",
            "Completed mentorship demo day with all five junior developers smiling proudly.",
            "Attachment to rapid outcomes breeds impatience; devotion to quality brings serenity and speed.",
            created_aarav_goals[2].id if len(created_aarav_goals) > 2 else None,
        ),
        (
            _d(-5),
            "Rebuilding Momentum After a Busy Week",
            "determined",
            "Grateful for resilience and a warm home-cooked meal after a long sprint.",
            "Refused to break the evening reading habit even when tired — read 12 gentle pages.",
            "Keep the floor of daily Sadhana humble enough that even on hard days the lamp stays lit.",
            created_aarav_goals[1].id if len(created_aarav_goals) > 1 else None,
        ),
    ]
    for edate, title, mood, grat, wins, less, gid in journal_data:
        db.session.add(
            JournalEntry(
                user_id=aarav.id,
                entry_date=edate,
                title=title,
                mood=mood,
                gratitude=grat,
                wins=wins,
                lessons=less,
                goal_id=gid,
            )
        )

    # 7. Notifications
    db.session.add_all(
        [
            Notification(
                user_id=aarav.id,
                title="Welcome to Sankalp (संकल्प)",
                message="Your sanctuary for purposeful goals, daily Sadhana, and self-reflection is ready.",
                kind="wisdom",
            ),
            Notification(
                user_id=aarav.id,
                title="6-Day Streak Luminous!",
                message="Your Brahma Muhurta ritual is glowing bright. Keep the diya lit today.",
                kind="success",
            ),
            Notification(
                user_id=aarav.id,
                title="Gentle Sankalp Reminder",
                message="'Organize Digital Archive & Paper-Free Home Office' is ready for a renewed target date.",
                kind="warning",
            ),
        ]
    )

    # 8. Audit Activity Logs
    db.session.add_all(
        [
            ActivityLog(
                user_id=admin.id,
                actor_email=admin.email,
                action="SYSTEM_INITIALIZED",
                details="Sankalp Sabha initialized with classical Subhashitas and Purushartha blueprints.",
                level="admin",
            ),
            ActivityLog(
                user_id=aarav.id,
                actor_email=aarav.email,
                action="GOAL_COMPLETED",
                details="Completed 'Mentor 5 Junior Developers in Clean Backend Design'.",
                level="success",
            ),
            ActivityLog(
                user_id=ananya.id,
                actor_email=ananya.email,
                action="USER_REGISTERED",
                details="New aspirant joined the Sankalp community.",
                level="info",
            ),
            ActivityLog(
                user_id=rohan.id,
                actor_email=rohan.email,
                action="GOAL_COMPLETED",
                details="Completed 'Perform Evening Flute Recital at Community Sabha'.",
                level="success",
            ),
        ]
    )

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
