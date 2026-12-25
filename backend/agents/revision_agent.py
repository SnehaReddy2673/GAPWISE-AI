
from datetime import date, timedelta
from pathlib import Path
import os
import json
import time

from dotenv import load_dotenv
from google import genai

from .base import BaseAgent


# =====================================================
# CONFIGURATION
# =====================================================

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)


# =====================================================
# REVISION COACH
# =====================================================


class RevisionAgent(BaseAgent):

    def get_ai_revision_plan(self, topic, mastery, performance, weak_topics):

        # 8 spaces: method contents
        print("Checking Gemini...")

        if not GEMINI_API_KEY:
            # 12 spaces: inside if
            print("API key missing")
            return None

        client = genai.Client(api_key=GEMINI_API_KEY)

        prompt = f"""
You are GAPWISE AI's intelligent Revision Coach.

Create a personalised spaced repetition plan.

STUDENT INFORMATION:

Topic: {topic}
Mastery information: {json.dumps(mastery)}
Recent performance: {json.dumps(performance)}
Weak topics: {json.dumps(weak_topics)}

REQUIREMENTS:

1. Create exactly four revision sessions.
2. Use revision intervals appropriate to the student's performance.
3. Suggested intervals can include 1, 3, 7 and 14 days.
4. Weak understanding should receive earlier revision.
5. Strong understanding can receive longer intervals.
6. Every session must contain:
   - after_days
   - task
   - activity_type
   - objective
   - duration_minutes
   - recall_question
7. Include a short explanation of why this schedule
   suits the student's current performance.
8. Do not claim mastery without evidence.
9. Make the tasks practical and specific.

Return ONLY valid JSON in this structure:

{{
    "overall_feedback": "Personalised feedback",
    "revision_strategy": "Explanation of the strategy",
    "schedule": [
        {{
            "after_days": 1,
            "task": "Revision task",
            "activity_type": "Active Recall",
            "objective": "Learning objective",
            "duration_minutes": 15,
            "recall_question": "Question for the student"
        }}
    ],
    "recommendation": "Final recommendation"
}}
"""

        
        for attempt in range(4):
            try:
                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=prompt,
                    config={
                        "response_mime_type": "application/json"
                    }
                )

                result = json.loads(response.text)

                if not isinstance(result, dict):
                    raise ValueError("Invalid AI response format")

                if not isinstance(result.get("schedule"), list):
                    raise ValueError("Missing revision schedule")

                if len(result["schedule"]) != 4:
                    raise ValueError("Expected four revision sessions")

                return result

            except Exception as e:
                print(
                    f"REVISION COACH GEMINI ERROR "
                    f"(Attempt {attempt + 1}/4): {repr(e)}"
                )

                if attempt < 3:
                    time.sleep(3 * (attempt + 1))

        print("REVISION COACH: Using fallback plan.")
        return None



    # =================================================
    # FALLBACK REVISION PLAN
    # =================================================

    def get_fallback_plan(self, topic):

        intervals = [1, 3, 7, 14]

        tasks = [
            {
                "task": "Recall the concept without looking at notes.",
                "activity_type": "Active Recall",
                "objective": "Check your memory of the basic concepts.",
                "duration_minutes": 15,
                "recall_question": f"What are the main ideas of {topic}?"
            },
            {
                "task": "Solve three questions based on the topic.",
                "activity_type": "Practice",
                "objective": "Improve your ability to apply the concept.",
                "duration_minutes": 20,
                "recall_question": f"How would you apply {topic} to a problem?"
            },
            {
                "task": "Explain the concept in your own words.",
                "activity_type": "Teach Back",
                "objective": "Identify concepts that you cannot explain clearly.",
                "duration_minutes": 20,
                "recall_question": f"Can you explain {topic} without using your notes?"
            },
            {
                "task": "Take a short self-test.",
                "activity_type": "Assessment",
                "objective": "Evaluate your understanding and identify remaining gaps.",
                "duration_minutes": 25,
                "recall_question": f"What are the most important questions from {topic}?"
            }
        ]

        today = date.today()

        schedule = []

        for i, days in enumerate(intervals):

            session = tasks[i].copy()

            session["day"] = i + 1
            session["after_days"] = days
            session["date"] = (
                today + timedelta(days=days)
            ).isoformat()

            schedule.append(session)

        return {
            "topic": topic,
            "overall_feedback": (
                "A spaced revision plan has been created "
                "to help strengthen your understanding."
            ),
            "revision_strategy": (
                "The plan combines active recall, practice, "
                "teach-back and self-assessment."
            ),
            "schedule": schedule,
            "recommendation": (
                "Complete each session and pay attention "
                "to questions you find difficult."
            ),
            "ai_powered": False
        }

    # =================================================
    # MAIN AGENT
    # =================================================

    def run(self, payload, learner):

        topic = str(
            payload.get("topic", "Untitled topic")
        ).strip()

        if not topic:
            topic = "Untitled topic"

        mastery = payload.get("mastery", {})
        performance = payload.get("performance", {})
        weak_topics = payload.get("weak_topics", [])

        ai_result = self.get_ai_revision_plan(
            topic,
            mastery,
            performance,
            weak_topics
        )

        if ai_result:

            today = date.today()

            schedule = ai_result.get("schedule", [])

            for index, session in enumerate(schedule):

                days = session.get(
                    "after_days",
                    [1, 3, 7, 14][min(index, 3)]
                )

                session["day"] = index + 1
                session["after_days"] = days
                session["date"] = (
                    today + timedelta(days=days)
                ).isoformat()

            return {
                "topic": topic,
                "overall_feedback": ai_result.get(
                    "overall_feedback", ""
                ),
                "revision_strategy": ai_result.get(
                    "revision_strategy", ""
                ),
                "schedule": schedule,
                "recommendation": ai_result.get(
                    "recommendation", ""
                ),
                "ai_powered": True
            }

        return self.get_fallback_plan(topic)
