
import sqlite3
from pathlib import Path
from datetime import date, timedelta


# =====================================================
# DATABASE CONFIGURATION
# =====================================================

DB_PATH = Path(__file__).parent / "data" / "gapwise.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


# =====================================================
# DATABASE INITIALIZATION
# =====================================================

def init_db():
    with connect() as con:

        # Student profile
        con.execute("""
            CREATE TABLE IF NOT EXISTS learner (
                id INTEGER PRIMARY KEY CHECK(id=1),
                name TEXT NOT NULL DEFAULT 'Student',
                preferred_language TEXT NOT NULL DEFAULT 'English',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        con.execute("""
            INSERT OR IGNORE INTO learner
            (id, name, preferred_language)
            VALUES (1, 'Student', 'English')
        """)

        # Agent activity history
        con.execute("""
            CREATE TABLE IF NOT EXISTS learning_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent TEXT NOT NULL,
                event_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Exam-based mastery
        con.execute("""
            CREATE TABLE IF NOT EXISTS mastery (
                topic TEXT PRIMARY KEY,
                attempts INTEGER DEFAULT 0,
                correct INTEGER DEFAULT 0,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Revision plans
        con.execute("""
            CREATE TABLE IF NOT EXISTS revision_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                overall_feedback TEXT,
                revision_strategy TEXT,
                recommendation TEXT,
                ai_powered INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Individual revision sessions
        con.execute("""
            CREATE TABLE IF NOT EXISTS revision_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_id INTEGER NOT NULL,
                day INTEGER NOT NULL,
                after_days INTEGER NOT NULL,
                scheduled_date TEXT NOT NULL,
                task TEXT NOT NULL,
                activity_type TEXT,
                objective TEXT,
                duration_minutes INTEGER DEFAULT 15,
                recall_question TEXT,
                status TEXT DEFAULT 'pending',
                accuracy INTEGER,
                student_feedback TEXT,
                completed_at TEXT,

                FOREIGN KEY(plan_id)
                    REFERENCES revision_plans(id)
                    ON DELETE CASCADE,

                UNIQUE(plan_id, day)
            )
        """)


# =====================================================
# LEARNER PROFILE
# =====================================================

def get_learner():
    with connect() as con:
        row = con.execute(
            "SELECT * FROM learner WHERE id=1"
        ).fetchone()

        return dict(row)


def update_learner(name, language):
    with connect() as con:
        con.execute("""
            UPDATE learner
            SET name=?, preferred_language=?
            WHERE id=1
        """, (name, language))

        return dict(
            con.execute(
                "SELECT * FROM learner WHERE id=1"
            ).fetchone()
        )


# =====================================================
# LEARNING EVENTS
# =====================================================

def save_event(agent, event_type, payload):
    import json

    with connect() as con:
        con.execute("""
            INSERT INTO learning_events
            (agent, event_type, payload)
            VALUES (?, ?, ?)
        """, (
            agent,
            event_type,
            json.dumps(payload)
        ))


def get_events(limit=20):
    with connect() as con:
        rows = con.execute("""
            SELECT *
            FROM learning_events
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]


# =====================================================
# EXAM MASTERY
# =====================================================

def save_mastery(details):
    with connect() as con:
        for item in details:

            topic = item.get("topic", "General")
            correct = int(item.get("is_correct", False))

            con.execute("""
                INSERT INTO mastery
                (topic, attempts, correct)
                VALUES (?, 1, ?)

                ON CONFLICT(topic)
                DO UPDATE SET
                    attempts = attempts + 1,
                    correct = correct + excluded.correct,
                    updated_at = CURRENT_TIMESTAMP
            """, (topic, correct))


def get_mastery():
    with connect() as con:
        rows = con.execute("""
            SELECT
                topic,
                attempts,
                correct,
                ROUND(100.0 * correct / attempts, 1) AS accuracy,
                updated_at
            FROM mastery
            ORDER BY accuracy ASC
        """).fetchall()

        return [dict(row) for row in rows]


# =====================================================
# REVISION PLAN STORAGE
# =====================================================

def save_revision_plan(plan):
    
    with connect() as con:

        cursor = con.execute("""
            INSERT INTO revision_plans (
                topic,
                overall_feedback,
                revision_strategy,
                recommendation,
                ai_powered
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            plan["topic"],
            plan.get("overall_feedback", ""),
            plan.get("revision_strategy", ""),
            plan.get("recommendation", ""),
            int(plan.get("ai_powered", False))
        ))

        plan_id = cursor.lastrowid
        today = date.today()

        for index, session in enumerate(plan.get("schedule", [])):

            after_days = int(
                session.get("after_days", [1, 3, 7, 14][min(index, 3)])
            )

            scheduled_date = session.get("date") or (
                today + timedelta(days=after_days)
            ).isoformat()

            con.execute("""
                INSERT INTO revision_sessions (
                    plan_id,
                    day,
                    after_days,
                    scheduled_date,
                    task,
                    activity_type,
                    objective,
                    duration_minutes,
                    recall_question
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                plan_id,
                index + 1,
                after_days,
                scheduled_date,
                session.get("task", ""),
                session.get("activity_type", ""),
                session.get("objective", ""),
                int(session.get("duration_minutes", 15)),
                session.get("recall_question", "")
            ))

    # Fetch only after the insert transaction has committed.
    return get_revision_plan(plan_id)


# =====================================================
# REVISION PLAN RETRIEVAL
# =====================================================

def get_revision_plan(plan_id):

    with connect() as con:

        plan = con.execute("""
            SELECT *
            FROM revision_plans
            WHERE id=?
        """, (plan_id,)).fetchone()

        if not plan:
            return None

        result = dict(plan)

        result["ai_powered"] = bool(result["ai_powered"])

        sessions = con.execute("""
            SELECT *
            FROM revision_sessions
            WHERE plan_id=?
            ORDER BY day ASC
        """, (plan_id,)).fetchall()

        result["schedule"] = [dict(row) for row in sessions]

        return result


def get_revision_history(limit=20):

    with connect() as con:

        plans = con.execute("""
            SELECT id
            FROM revision_plans
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [
        get_revision_plan(row["id"])
        for row in plans
    ]


# =====================================================
# COMPLETE REVISION SESSION
# =====================================================

def complete_revision_session(session_id, accuracy, feedback=""):

    today = date.today()

    with connect() as con:

        session = con.execute("""
            SELECT *
            FROM revision_sessions
            WHERE id=?
        """, (session_id,)).fetchone()

        if not session:
            return None

        if session["status"] == "completed":
            raise ValueError("This revision session is already completed.")

        con.execute("""
            UPDATE revision_sessions
            SET
                status='completed',
                accuracy=?,
                student_feedback=?,
                completed_at=CURRENT_TIMESTAMP
            WHERE id=?
        """, (accuracy, feedback, session_id))

        # Find the next pending session in the same plan.
        next_session = con.execute("""
            SELECT *
            FROM revision_sessions
            WHERE plan_id=?
              AND status='pending'
              AND day > ?
            ORDER BY day ASC
            LIMIT 1
        """, (
            session["plan_id"],
            session["day"]
        )).fetchone()

        adaptation = "No further sessions need rescheduling."

        if next_session:

            if accuracy < 50:
                interval = 1
                adaptation = "Earlier revision scheduled: more foundational practice is recommended."

            elif accuracy < 70:
                interval = 2
                adaptation = "Revision brought forward to strengthen understanding."

            elif accuracy < 90:
                interval = max(
                    1,
                    (date.fromisoformat(next_session["scheduled_date"]) - today).days
                )
                adaptation = "The existing revision interval is maintained."

            else:
                interval = 5
                adaptation = "A longer interval is suitable for the next recall check."

            new_date = (today + timedelta(days=interval)).isoformat()

            con.execute("""
                UPDATE revision_sessions
                SET scheduled_date=?
                WHERE id=?
            """, (
                new_date,
                next_session["id"]
            ))

        updated_session = con.execute("""
            SELECT *
            FROM revision_sessions
            WHERE id=?
        """, (session_id,)).fetchone()

        updated_next = None

        if next_session:
            updated_next = con.execute("""
                SELECT *
                FROM revision_sessions
                WHERE id=?
            """, (next_session["id"],)).fetchone()

        return {
            "completed_session": dict(updated_session),
            "next_session": dict(updated_next) if updated_next else None,
            "adaptation": adaptation
        }

# =====================================================
# GAPWISE STUDENT BRAIN
# =====================================================

def get_student_brain():

    import json

    # 1. Student profile
    learner = get_learner()

    # 2. Concept mastery
    mastery = get_mastery()

    weak_topics = [
        item for item in mastery
        if item["accuracy"] < 70
    ]

    mastered_topics = [
        item for item in mastery
        if item["accuracy"] >= 85
    ]

    # 3. Recent learning activity
    events = get_events(30)

    for event in events:
        try:
            event["payload"] = json.loads(event["payload"])
        except (json.JSONDecodeError, TypeError):
            pass

    # 4. Revision history
    revision_history = get_revision_history(10)

    all_sessions = []

    for plan in revision_history:
        all_sessions.extend(plan.get("schedule", []))

    completed_sessions = [
        session for session in all_sessions
        if session.get("status") == "completed"
    ]

    pending_sessions = [
        session for session in all_sessions
        if session.get("status") == "pending"
    ]

    # 5. Learning statistics
    total_attempts = sum(
        item["attempts"] for item in mastery
    )

    total_correct = sum(
        item["correct"] for item in mastery
    )

    overall_accuracy = (
        round(100 * total_correct / total_attempts, 1)
        if total_attempts > 0 else 0
    )

    return {
        **learner,

        "mastery": mastery,

        "weak_topics": weak_topics,

        "mastered_topics": mastered_topics,

        "recent_events": events,

        "revision_history": revision_history,

        "revision_summary": {
            "total_plans": len(revision_history),
            "completed_sessions": len(completed_sessions),
            "pending_sessions": len(pending_sessions)
        },

        "learning_statistics": {
            "total_attempts": total_attempts,
            "total_correct": total_correct,
            "overall_accuracy": overall_accuracy,
            "topics_tracked": len(mastery),
            "weak_topic_count": len(weak_topics),
            "mastered_topic_count": len(mastered_topics)
        }
    }
