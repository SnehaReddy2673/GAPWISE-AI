import os
import json
import time
from pathlib import Path
from collections import defaultdict

from dotenv import load_dotenv
from google import genai

from .base import BaseAgent


# --------------------------------------------------
# GEMINI CONFIGURATION
# --------------------------------------------------

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)


# --------------------------------------------------
# GAP DETECTIVE AGENT
# --------------------------------------------------

class GapAgent(BaseAgent):

    name = "Gap Detective"

    def __init__(self):
        self.client = None

        if GEMINI_API_KEY:
            try:
                self.client = genai.Client(
                    api_key=GEMINI_API_KEY
                )
            except Exception:
                self.client = None

    # --------------------------------------------------
    # GEMINI REQUEST WITH RETRIES
    # --------------------------------------------------

    def get_gemini_analysis(self, prompt):

        if not self.client:
            return None

        for attempt in range(3):

            try:
                response = self.client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=prompt,
                    config={
                        "response_mime_type": "application/json"
                    }
                )

                result = json.loads(response.text)

                return result

            except Exception as error:

                print(
                    f"Gap Detective attempt {attempt + 1} failed: "
                    f"{type(error).__name__}"
                )

                if attempt < 2:
                    time.sleep(2 * (attempt + 1))

        return None

    # --------------------------------------------------
    # PREPARE STUDENT PERFORMANCE DATA
    # --------------------------------------------------

    def prepare_attempts(self, attempts):

        prepared = []

        for index, item in enumerate(attempts):

            if not isinstance(item, dict):
                continue

            prepared.append({
                "question_number": index + 1,
                "topic": item.get("topic", "General"),
                "is_correct": item.get("is_correct"),
                "question": item.get("question", ""),
                "student_answer": item.get(
                    "student_answer",
                    item.get("selected_answer", "")
                ),
                "correct_answer": item.get(
                    "correct_answer",
                    ""
                ),
                "time_taken": item.get("time_taken"),
                "confidence": item.get("confidence"),
                "error_type": item.get("error_type", ""),
                "explanation": item.get("explanation", "")
            })

        return prepared

    # --------------------------------------------------
    # AI ROOT CAUSE ANALYSIS
    # --------------------------------------------------

    def analyse_with_ai(self, attempts, learner):

        prompt = f"""
You are GAP DETECTIVE, an expert AI academic diagnostic agent.

Your responsibility is to identify the possible reasons
behind a student's learning difficulties using actual
performance evidence.

STUDENT PROFILE:
{json.dumps(learner, ensure_ascii=False, default=str)}

TEST PERFORMANCE:
{json.dumps(attempts, ensure_ascii=False, default=str)}

YOUR TASK:

Analyse the student's performance carefully.

1. Identify topics where the student needs improvement.

2. Classify each observed difficulty using one of these:
   - Conceptual Gap
   - Calculation Error
   - Misinterpretation
   - Careless Mistake
   - Application Gap
   - Time Management
   - Insufficient Evidence

3. For each gap, list 1 to 3 short prerequisite concepts
   worth checking, most basic first.

4. Explain the evidence behind every diagnosis.

5. Recommend a practical action for each gap.

6. Assign priority:
   - Critical
   - High
   - Medium
   - Low

7. Assign confidence from 0 to 100.

IMPORTANT RULES:

- Do not assume every incorrect answer is a conceptual gap.
- A single wrong answer is not enough to establish a
  recurring weakness.
- Do not invent student mistakes or missing prerequisites.
- If the available evidence is insufficient, say so.
- A wrong answer marked "Sure" suggests a possible
  misconception; flag it first.
- Consider correct answers as well as incorrect answers.
- Do not confuse speed with understanding.
- Use simple, student-friendly language.
- Make recommendations specific and actionable.

RETURN ONLY VALID JSON IN THIS FORMAT:

{{
  "overall_summary": "Performance diagnosis",
  "strengths": [
    "Observed student strength"
  ],
  "gaps": [
    {{
      "topic": "Topic name",
      "gap_type": "Conceptual Gap",
      "severity": "High",
      "confidence": 80,
      "evidence": "Evidence from the test",
      "possible_root_cause": "Why the mistake may have happened",
      "missing_prerequisites": [
        "Prerequisite concept"
      ],
      "recommended_action": "What the student should do next",
      "suggested_agent": "concept"
    }}
  ],
  "next_steps": [
    "Recommended next step"
  ],
  "message": "Encouraging final message"
}}

If there are no identifiable gaps, return an empty gaps array.
"""

        return self.get_gemini_analysis(prompt)

    # --------------------------------------------------
    # FALLBACK ANALYSIS WITHOUT GEMINI
    # --------------------------------------------------

    def fallback_analysis(self, attempts):

        topic_data = defaultdict(
            lambda: {
                "total": 0,
                "incorrect": 0
            }
        )

        for item in attempts:

            topic = item.get("topic") or "General"

            topic_data[topic]["total"] += 1

            if item.get("is_correct") is False:
                topic_data[topic]["incorrect"] += 1

        gaps = []

        for topic, data in topic_data.items():

            incorrect = data["incorrect"]
            total = data["total"]

            if incorrect == 0:
                continue

            accuracy = round(
                ((total - incorrect) / total) * 100
            )

            gaps.append({
                "topic": topic,
                "gap_type": "Insufficient Evidence",
                "severity": (
                    "High" if incorrect >= 2 else "Medium"
                ),
                "confidence": 40,
                "evidence": (
                    f"{incorrect} incorrect answer(s) "
                    f"out of {total} attempt(s). "
                    f"Accuracy: {accuracy}%."
                ),
                "possible_root_cause": (
                    "The reason for the incorrect answer "
                    "needs further investigation."
                ),
                "missing_prerequisites": [],
                "recommended_action": (
                    "Review the question and explain your "
                    "reasoning to identify the actual difficulty."
                ),
                "suggested_agent": "concept",
                "incorrect_answers": incorrect,
                "total_attempts": total
            })

        gaps.sort(
            key=lambda item: item["severity"] == "High",
            reverse=True
        )

        return {
            "overall_summary": (
                "Your performance has been analysed using "
                "available test results."
            ),
            "strengths": [
                "Correct answers have been considered "
                "in the performance analysis."
            ],
            "gaps": gaps,
            "next_steps": [
                "Review the questions you answered incorrectly.",
                "Identify whether the issue was conceptual "
                "or related to calculations.",
                "Practise similar questions."
            ],
            "message": (
                "Every mistake gives us an opportunity "
                "to understand how you learn."
            ),
            "ai_powered": False
        }

    # --------------------------------------------------
    # MAIN AGENT EXECUTION
    # --------------------------------------------------

    def run(self, payload, learner):

        attempts = payload.get("details", [])

        if not isinstance(attempts, list):
            attempts = []

        if not attempts:

            return {
                "gaps": [],
                "overall_summary": (
                    "There is not enough performance data yet."
                ),
                "message": (
                    "Complete a mock test first so I can "
                    "identify evidence-based learning gaps."
                ),
                "ai_powered": False
            }

        prepared_attempts = self.prepare_attempts(
            attempts
        )

        if not prepared_attempts:

            return {
                "gaps": [],
                "message": (
                    "I could not find valid question attempts "
                    "to analyse. Please complete another test."
                ),
                "ai_powered": False
            }

        # Try Gemini-powered diagnosis

        ai_result = self.analyse_with_ai(
            prepared_attempts,
            learner
        )

        if ai_result:

            ai_result["ai_powered"] = True

            # Ensure expected fields exist

            ai_result.setdefault("gaps", [])
            ai_result.setdefault("strengths", [])
            ai_result.setdefault("next_steps", [])
            ai_result.setdefault(
                "overall_summary",
                "Your performance analysis is complete."
            )
            ai_result.setdefault(
                "message",
                "Your learning gaps have been analysed."
            )

            return ai_result

        # Use fallback if Gemini is unavailable

        return self.fallback_analysis(
            prepared_attempts
        )