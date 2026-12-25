
import os
import json
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from .base import BaseAgent


# ==========================================
# CONFIGURATION
# ==========================================

BACKEND_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BACKEND_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)


class StrategyAgent(BaseAgent):

    name = "Study Strategist"

    # ==========================================
    # GEMINI CONNECTION
    # ==========================================

    def get_gemini_response(self, prompt):

        if not GEMINI_API_KEY:
            raise ValueError("Gemini API key is missing.")

        client = genai.Client(
            api_key=GEMINI_API_KEY
        )

        for attempt in range(3):

            try:

                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.4
                    )
                )

                return json.loads(response.text)

            except Exception:

                if attempt == 2:
                    raise

                time.sleep(2 * (attempt + 1))

    # ==========================================
    # FALLBACK PLAN
    # ==========================================

    def fallback_plan(self, hours, subjects, topics, weak_topics):

        total_minutes = hours * 60

        selected_topics = weak_topics + [
            topic for topic in topics
            if topic not in weak_topics
        ]

        if not selected_topics:
            selected_topics = subjects or [
                "Your selected study material"
            ]

        selected_topics = list(dict.fromkeys(selected_topics))

        revision = int(total_minutes * 0.30)
        learning = int(total_minutes * 0.30)
        practice = int(total_minutes * 0.25)
        recall = total_minutes - revision - learning - practice

        schedule = [
            {
                "time": "Session 1",
                "activity": "Concept revision",
                "topic": selected_topics[0],
                "minutes": revision,
                "reason": "Strengthen your understanding of this topic."
            },
            {
                "time": "Session 2",
                "activity": "Concept learning",
                "topic": selected_topics[min(1, len(selected_topics) - 1)],
                "minutes": learning,
                "reason": "Build a stronger conceptual foundation."
            },
            {
                "time": "Session 3",
                "activity": "Practice questions",
                "topic": ", ".join(selected_topics),
                "minutes": practice,
                "reason": "Apply your knowledge through problem solving."
            },
            {
                "time": "Session 4",
                "activity": "Active recall and error review",
                "topic": ", ".join(selected_topics),
                "minutes": recall,
                "reason": "Check retention and identify mistakes."
            }
        ]

        return {
            "daily_goal": "Strengthen your selected topics through learning, practice and revision.",
            "priority_topics": selected_topics,
            "schedule": schedule,
            "study_tips": [
                "Take short breaks between focused study sessions.",
                "Attempt questions before checking their solutions.",
                "Review your mistakes at the end of the day."
            ],
            "exam_strategy": "Follow the schedule consistently and adjust your priorities as your understanding improves.",
            "available_hours": hours,
            "total_study_minutes": total_minutes,
            "ai_powered": False
        }

    # ==========================================
    # MAIN AGENT
    # ==========================================

    def run(self, payload, learner):

        # Available hours

        try:
            hours = int(payload.get("hours", 3))
        except (TypeError, ValueError):
            hours = 3

        hours = max(1, min(12, hours))

        # Student inputs

        subjects = payload.get("subjects", [])
        topics = payload.get("topics", [])
        weak_topics = payload.get("weak_topics", [])

        def normalise_list(value):

            if isinstance(value, str):
                value = value.replace(";", ",")

                return [
                    item.strip()
                    for item in value.split(",")
                    if item.strip()
                ]

            if isinstance(value, list):
                return [
                    str(item).strip()
                    for item in value
                    if str(item).strip()
                ]

            return []

        subjects = normalise_list(subjects)
        topics = normalise_list(topics)
        weak_topics = normalise_list(weak_topics)

        exam_date = payload.get(
            "exam_date",
            "Not specified"
        )

        preferred_language = learner.get(
            "preferred_language",
            "English"
        )

        # ==========================================
        # VALIDATION
        # ==========================================

        if not subjects and not topics:

            return {
                "error": "Please enter at least one subject or topic.",
                "ai_powered": False
            }

        # ==========================================
        # STUDENT CONTEXT
        # ==========================================

        learner_context = {
            "available_hours": hours,
            "subjects": subjects,
            "topics": topics,
            "weak_topics": weak_topics,
            "exam_date": exam_date,
            "preferred_language": preferred_language
        }

        # ==========================================
        # GEMINI PROMPT
        # ==========================================

        prompt = f"""
You are GAPWISE AI's Study Strategist.

Create a personalised, realistic daily study timetable.

STUDENT INFORMATION:

{json.dumps(learner_context, ensure_ascii=False)}

IMPORTANT REQUIREMENTS:

1. Use the exact subjects provided by the student.

2. Include EVERY topic provided by the student in the schedule.

3. Never replace student-provided topics with generic names
   such as Core Subject A or Core Subject B.

4. Give additional priority to weak topics.

5. Balance concept learning, revision, problem solving
   and active recall.

6. Consider the upcoming exam date if provided.

7. If the exam is approaching, organise the schedule
   to prioritise important revision and practice.

8. Do not invent an exam date.

9. Keep the total study time within the available hours.

10. Include realistic study sessions.

11. Breaks should be suggested separately and should
    not count towards study minutes.

12. Explain why each session is important.

13. Use the preferred language where appropriate:
    {preferred_language}

14. Avoid generic placeholder topics.

15. If the student provides multiple topics, distribute
    them across the available study sessions.

RETURN ONLY VALID JSON:

{{
    "daily_goal": "Main goal for today",

    "priority_topics": [
        "Student's actual topic 1",
        "Student's actual topic 2"
    ],

    "schedule": [
        {{
            "time": "Session 1",
            "activity": "Concept learning",
            "topic": "Exact student-provided topic",
            "minutes": 45,
            "reason": "Why this session is important"
        }}
    ],

    "study_tips": [
        "Take short breaks between sessions",
        "Use active recall",
        "Review mistakes"
    ],

    "exam_strategy": "Advice based on the exam date"
}}

The total minutes across all schedule sessions must
not exceed {hours * 60} minutes.

Every requested topic must appear in at least one
schedule entry.
"""

        # ==========================================
        # GEMINI EXECUTION
        # ==========================================

        try:

            result = self.get_gemini_response(prompt)

            schedule = result.get("schedule", [])

            if not isinstance(schedule, list) or not schedule:
                raise ValueError("Gemini returned an invalid schedule.")

            # ==========================================
            # CHECK AND ADJUST SCHEDULE
            # ==========================================

            cleaned_schedule = []
            remaining_minutes = hours * 60

            for task in schedule:

                if not isinstance(task, dict):
                    continue

                try:
                    minutes = max(
                        0,
                        int(task.get("minutes", 0))
                    )
                except (TypeError, ValueError):
                    continue

                if minutes == 0 or remaining_minutes <= 0:
                    continue

                adjusted_minutes = min(
                    minutes,
                    remaining_minutes
                )

                cleaned_task = {
                    "time": str(task.get("time", "Study session")),
                    "activity": str(task.get("activity", "Study")),
                    "topic": str(task.get("topic", "")),
                    "minutes": adjusted_minutes,
                    "reason": str(task.get("reason", "Improve understanding."))
                }

                cleaned_schedule.append(cleaned_task)

                remaining_minutes -= adjusted_minutes

            if not cleaned_schedule:
                raise ValueError("No valid study sessions were generated.")

            # ==========================================
            # RESULT
            # ==========================================

            result["schedule"] = cleaned_schedule

            result["available_hours"] = hours

            result["total_study_minutes"] = sum(
                task["minutes"]
                for task in cleaned_schedule
            )

            result["ai_powered"] = True

            return result

        except Exception as error:

            print(
                "STUDY STRATEGIST GEMINI ERROR:",
                repr(error)
            )

            fallback = self.fallback_plan(
                hours,
                subjects,
                topics,
                weak_topics
            )

            fallback["error"] = (
                "Gemini is temporarily unavailable. "
                "A fallback study plan has been created."
            )


            return fallback
