
import os
import json
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from .base import BaseAgent


# ==================================================
# GEMINI CONFIGURATION
# ==================================================

BACKEND_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BACKEND_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)


class DoubtAgent(BaseAgent):

    name = "Doubt Solver"

    # ==================================================
    # GEMINI RESPONSE
    # ==================================================

    def get_gemini_response(self, prompt):

        if not GEMINI_API_KEY:
            print("DOUBT SOLVER: Gemini API key missing.")
            return None

        client = genai.Client(api_key=GEMINI_API_KEY)

        for attempt in range(3):

            try:

                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.3
                    )
                )

                return json.loads(response.text)

            except Exception as error:

                print(
                    f"DOUBT SOLVER ERROR "
                    f"(Attempt {attempt + 1}/3):",
                    repr(error)
                )

                if attempt < 2:
                    time.sleep(2 * (attempt + 1))

        return None

    # ==================================================
    # FALLBACK RESPONSE
    # ==================================================

    def get_fallback_response(self, question):

        return {
            "detected_subject": "Not identified",
            "detected_topic": "General concept",
            "core_concept": "Review the main concept related to your question.",
            "understanding": "Your question needs further analysis.",
            "hint": "Identify the important information given in the question.",
            "solution_steps": [
                {
                    "step": 1,
                    "heading": "Understand the question",
                    "explanation": "Read the question carefully and identify what is being asked."
                },
                {
                    "step": 2,
                    "heading": "Identify the concept",
                    "explanation": "Recall the formula, definition, or principle related to the question."
                },
                {
                    "step": 3,
                    "heading": "Apply the concept",
                    "explanation": "Use the relevant concept to work towards the answer."
                }
            ],
            "final_answer": "Please try again when the AI service is available.",
            "common_mistake": "Applying a formula without checking whether it is relevant.",
            "check_question": "Can you explain which concept is used in this question?",
            "possible_learning_gap": "The underlying concept may need revision.",
            "ai_powered": False
        }

    # ==================================================
    # MAIN DOUBT SOLVER
    # ==================================================

    def run(self, payload, learner):

        question = (
            payload.get("question")
            or payload.get("message")
            or payload.get("doubt")
            or ""
        ).strip()

        subject = payload.get("subject", "Auto Detect")
        preferred_language = learner.get(
            "preferred_language",
            "English"
        )

        mode = payload.get("mode", "explain")

        if not question:

            return {
                "error": "Please enter your question.",
                "ai_powered": False
            }

        if mode not in ["hint", "explain"]:
            mode = "explain"

        # ==================================================
        # PROMPT
        # ==================================================

        if mode == "hint":

            instruction = """
            Do not reveal the final answer.

            Give the student:
            1. The underlying concept.
            2. A small clue.
            3. The first step they should attempt.
            4. One guiding question.

            Encourage the student to solve it independently.
            """

        else:

            instruction = """
            Explain the solution in a clear teaching format.

            Include:
            1. Identify the subject and topic.
            2. Explain the core concept.
            3. Explain what the question is asking.
            4. Show the solution step by step.
            5. Give the final answer.
            6. Explain common mistakes.
            7. Ask one question to check understanding.

            Do not skip reasoning steps.
            If numerical values are involved, show calculations.
            If information is missing, clearly state the assumption.
            """

        prompt = f"""
You are DOUBT SOLVER, an intelligent AI tutor
inside the GAPWISE AI multi-agent learning system.

STUDENT QUESTION:
{question}

SUBJECT:
{subject}

STUDENT'S PREFERRED LANGUAGE:
{preferred_language}

RESPONSE MODE:
{mode}

INSTRUCTIONS:
{instruction}

IMPORTANT RULES:

- First understand the actual question.
- Do not invent facts or missing numerical values.
- Use simple, student-friendly explanations.
- Explain technical terms when necessary.
- Use correct formulas and calculations.
- If the question is ambiguous, mention the ambiguity.
- Keep the explanation relevant to the question.
- Respond in the student's preferred language when possible.
- Identify possible conceptual learning gaps.
- Do not claim that the student has mastered a concept
  based on a single question.

Return ONLY valid JSON in this exact structure:

{{
    "detected_subject": "Subject name",
    "detected_topic": "Specific topic",
    "core_concept": "Main concept involved",
    "understanding": "What the question is asking",
    "hint": "A useful hint",
    "solution_steps": [
        {{
            "step": 1,
            "heading": "Step heading",
            "explanation": "Detailed explanation"
        }}
    ],
    "final_answer": "Final answer or a note that it is withheld in hint mode",
    "common_mistake": "A likely mistake students make",
    "check_question": "A question to check understanding",
    "possible_learning_gap": "A possible concept the student should revise"
}}
"""

        result = self.get_gemini_response(prompt)

        if not result:

            fallback = self.get_fallback_response(question)
            fallback["mode"] = mode
            return fallback

        result["ai_powered"] = True
        result["mode"] = mode

        if mode == "hint":
            result["final_answer"] = (
                "The final answer is hidden. "
                "Try solving it using the hint above!"
            )
            result["solution_steps"] = []

        return result
