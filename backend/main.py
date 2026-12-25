
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from database import (
    init_db,
    get_learner,
    update_learner,
    save_event,
    get_events,
    save_mastery,
    get_mastery,
    save_revision_plan,
    get_revision_plan,
    get_revision_history,
    complete_revision_session,
    get_student_brain
)

from orchestrator import Orchestrator


# =====================================================
# PATH CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
FRONTEND_DIR = ROOT_DIR / "frontend"


# =====================================================
# APPLICATION CONFIGURATION
# =====================================================

app = FastAPI(
    title="GAPWISE AI",
    version="1.0.0",
    description="A multi-agent AI tutoring ecosystem"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

agent_hub = Orchestrator()


# =====================================================
# DATABASE STARTUP
# =====================================================

@app.on_event("startup")
def startup():
    init_db()


# =====================================================
# REQUEST MODELS
# =====================================================

class Profile(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    preferred_language: str = Field(
        default="English",
        max_length=40
    )


class AgentRequest(BaseModel):
    agent: str
    payload: dict = Field(default_factory=dict)


class RevisionCompletion(BaseModel):
    accuracy: int = Field(ge=0, le=100)
    feedback: str = Field(default="", max_length=1000)


# =====================================================
# BASIC ROUTES
# =====================================================

@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "project": "GAPWISE AI",
        "agents": list(agent_hub.agents)
    }


# =====================================================
# LEARNER PROFILE
# =====================================================

@app.get("/api/profile")
def profile():
    return get_learner()


@app.put("/api/profile")
def profile_update(data: Profile):

    result = update_learner(
        data.name,
        data.preferred_language
    )

    save_event(
        "Shared Memory",
        "profile_updated",
        result
    )

    return result


# =====================================================
# MASTERY
# =====================================================

@app.get("/api/mastery")
def mastery():
    return get_mastery()


# =====================================================
# STUDENT BRAIN API
# =====================================================

@app.get("/api/student-brain")
def student_brain():
    return get_student_brain()


# =====================================================
# LEARNING EVENTS
# =====================================================

@app.get("/api/events")
def events():

    result = get_events()

    for event in result:
        try:
            event["payload"] = json.loads(event["payload"])
        except (json.JSONDecodeError, TypeError):
            pass

    return result


# =====================================================
# AGENT EXECUTION
# =====================================================

@app.post("/api/agent/execute")
def execute(data: AgentRequest):

    try:

        result = agent_hub.execute(
            data.agent,
            data.payload,
            get_student_brain()
        )

        agent_result = result["result"]

        # Save generated revision plans
        if data.agent == "revision":

            saved_plan = save_revision_plan(agent_result)

            agent_result["plan_id"] = saved_plan["id"]

        # Save exam performance
        if (
            data.agent == "exam"
            and data.payload.get("action") == "submit"
        ):

            save_mastery(
                agent_result.get("details", [])
            )

        # Save agent activity
        save_event(
            result["agent"],
            "agent_executed",
            {
                "input": data.payload,
                "output": agent_result
            }
        )

        return result

    except ValueError as exc:

        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )

    except Exception as exc:

        print("AGENT EXECUTION ERROR:", repr(exc))

        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while executing the agent."
        )


# =====================================================
# REVISION COACH — HISTORY
# =====================================================

@app.get("/api/revisions")
def revision_history(limit: int = 20):

    limit = max(1, min(limit, 100))

    return get_revision_history(limit)


# =====================================================
# REVISION COACH — INDIVIDUAL PLAN
# =====================================================

@app.get("/api/revisions/{plan_id}")
def revision_details(plan_id: int):

    plan = get_revision_plan(plan_id)

    if not plan:
        raise HTTPException(
            status_code=404,
            detail="Revision plan not found."
        )

    return plan


# =====================================================
# REVISION COACH — COMPLETE SESSION
# =====================================================

@app.post(
    "/api/revisions/{plan_id}/sessions/{session_id}/complete"
)
def revision_session_complete(
    plan_id: int,
    session_id: int,
    data: RevisionCompletion
):

    plan = get_revision_plan(plan_id)

    if not plan:
        raise HTTPException(
            status_code=404,
            detail="Revision plan not found."
        )

    session_exists = any(
        session["id"] == session_id
        for session in plan["schedule"]
    )

    if not session_exists:
        raise HTTPException(
            status_code=404,
            detail="Revision session not found in this plan."
        )

    try:

        result = complete_revision_session(
            session_id,
            data.accuracy,
            data.feedback
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Revision session not found."
            )

        save_event(
            "Revision Coach",
            "revision_session_completed",
            {
                "plan_id": plan_id,
                "session_id": session_id,
                "accuracy": data.accuracy,
                "feedback": data.feedback,
                "adaptation": result["adaptation"]
            }
        )

        return result

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


# =====================================================
# FRONTEND STATIC FILES
# MUST BE AT THE VERY BOTTOM
# =====================================================

if not FRONTEND_DIR.is_dir():
    raise RuntimeError(
        f"Frontend directory not found: {FRONTEND_DIR}"
    )

print("Frontend directory:", FRONTEND_DIR)
print("Frontend exists:", FRONTEND_DIR.exists())

app.mount(
    "/",
    StaticFiles(
        directory=str(FRONTEND_DIR),
        html=True,
        check_dir=True
    ),
    name="frontend"
)
