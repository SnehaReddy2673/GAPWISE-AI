
import os
import json
import time
from pathlib import Path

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
# FALLBACK LESSONS
# --------------------------------------------------

LESSONS = {
    "current electricity": (
        "Electric current is the rate at which electric charge flows. "
        "Formula: I = Q/t, where I is current in amperes, "
        "Q is charge in coulombs and t is time in seconds. "
        "Example: 10 coulombs passing in 2 seconds gives 5 amperes."
    ),

    "quadratic equations": (
        "A quadratic equation has the form ax² + bx + c = 0, "
        "where a is not zero. The sum of roots is -b/a, "
        "product is c/a, and discriminant is b² - 4ac."
    ),

    "atomic structure": (
        "An atom contains a nucleus with protons and neutrons, "
        "and electrons occupy regions around it. The maximum "
        "number of electrons in shell n is given by 2n² "
        "in the basic shell model."
    )
}


# --------------------------------------------------
# CONCEPT MASTER AGENT
# --------------------------------------------------

class ConceptAgent(BaseAgent):

    name = "Concept Master"

    # ----------------------------------------------
    # GEMINI TEXT RESPONSE WITH RETRIES
    # ----------------------------------------------

    def get_gemini_response(self, prompt):

        if not GEMINI_API_KEY:
            raise ValueError("Gemini API key is not configured.")

        client = genai.Client(api_key=GEMINI_API_KEY)

        last_error = None

        for attempt in range(3):

            try:

                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=prompt
                )

                if not response.text:
                    raise ValueError("Gemini returned an empty response.")

                return response.text.strip()

            except Exception as error:

                last_error = error

                print(
                    f"GEMINI ATTEMPT {attempt + 1} FAILED:",
                    repr(error)
                )

                if attempt < 2:
                    time.sleep(2 * (attempt + 1))

        raise last_error

    # ----------------------------------------------
    # GEMINI JSON RESPONSE
    # ----------------------------------------------

    def get_gemini_json(self, prompt):

        if not GEMINI_API_KEY:
            raise ValueError("Gemini API key is not configured.")

        client = genai.Client(api_key=GEMINI_API_KEY)

        last_error = None

        for attempt in range(3):

            try:

                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=prompt,
                    config={
                        "response_mime_type": "application/json"
                    }
                )

                if not response.text:
                    raise ValueError("Empty Gemini response.")

                return json.loads(response.text)

            except Exception as error:

                last_error = error

                print(
                    f"GEMINI JSON ATTEMPT {attempt + 1} FAILED:",
                    repr(error)
                )

                if attempt < 2:
                    time.sleep(2 * (attempt + 1))

        raise last_error

    # ----------------------------------------------
    # MAIN AGENT ROUTER
    # ----------------------------------------------

    def run(self, payload, learner):

        topic = payload.get("topic", "").strip()

        mode = payload.get("mode", "teach")

        language = learner.get(
            "preferred_language",
            "English"
        )

        if not topic:
            return {
                "error": "Please enter a topic."
            }

        # ==========================================
        # MODE 1: TEACH
        # ==========================================

        if mode == "teach":

            prompt = f"""
You are Concept Master, an expert educational AI tutor.

Topic: {topic}
Student preferred language: {language}

Teach the topic in the student's preferred language.

Follow this structure:

1. Simple definition.
2. Explanation from the basics.
3. Important principles and formulas.
4. Relatable real-world analogy.
5. One properly explained example.
6. Common student mistakes.
7. One question to check understanding.

Requirements:

- Use beginner-friendly language.
- Explain technical terms.
- Use scientifically accurate information.
- Do not invent facts or formulas.
- Distinguish analogies from literal scientific explanations.
- Make the explanation detailed but easy to understand.
"""

            try:

                lesson = self.get_gemini_response(prompt)

                return {
                    "topic": topic,
                    "lesson": lesson,
                    "question": (
                        f"In your own words, explain "
                        f"the most important idea behind {topic}."
                    ),
                    "ai_powered": True,
                    "stage": "teaching"
                }

            except Exception as error:

                print(
                    "CONCEPT MASTER TEACH ERROR:",
                    repr(error)
                )

                lesson = next(
                    (
                        value
                        for key, value in LESSONS.items()
                        if key in topic.lower()
                        or topic.lower() in key
                    ),
                    None
                )

                return {
                    "topic": topic,
                    "lesson": lesson or (
                        f"Let's learn {topic}. Start with "
                        "its definition, main principles and an example."
                    ),
                    "question": (
                        f"In your own words, explain {topic}."
                    ),
                    "ai_powered": False,
                    "note": "Gemini unavailable. Using fallback lesson."
                }

        # ==========================================
        # MODE 2: TEACH BACK
        # ==========================================

        elif mode == "teach_back":

            explanation = payload.get(
                "student_explanation",
                ""
            ).strip()

            if not explanation:

                return {
                    "feedback": "Write your explanation first.",
                    "mastery_verified": False
                }

            prompt = f"""
You are Concept Master, an expert educational AI tutor.

Topic: {topic}
Preferred language: {language}

Student explanation:
{explanation}

Evaluate these five dimensions:

1. Conceptual correctness
2. Completeness
3. Reasoning
4. Use of examples
5. Clarity

Provide:

- What the student understood correctly.
- What is missing or incorrect.
- Possible misconceptions, only when supported by evidence.
- Explanation of missing concepts.
- One specific improvement task.
- One targeted assessment question.

Be supportive but academically honest.

Do not claim the student has mastered the topic.
Do not assume understanding without evidence.

Return ONLY valid JSON:

{{
    "feedback": "Detailed evaluation",
    "improvement_task": "One improvement task",
    "assessment_question": "One targeted question"
}}

Use the preferred language for all values.
"""

            try:

                result = self.get_gemini_json(prompt)

                return {
                    "feedback": result.get("feedback", ""),
                    "improvement_task": result.get(
                        "improvement_task", ""
                    ),
                    "assessment_question": result.get(
                        "assessment_question", ""
                    ),
                    "mastery_verified": False,
                    "ai_powered": True,
                    "stage": "awaiting_assessment"
                }

            except Exception as error:

                print(
                    "CONCEPT MASTER TEACH-BACK ERROR:",
                    repr(error)
                )

                return {
                    "feedback": (
                        "Your explanation is a useful attempt. "
                        "Review the definition, main principle, "
                        "reasoning and examples."
                    ),
                    "mastery_verified": False,
                    "ai_powered": False,
                    "note": "Gemini unavailable."
                }

        # ==========================================
        # MODE 3: ASSESS STUDENT ANSWER
        # ==========================================

        elif mode == "assess_answer":

            question = payload.get(
                "assessment_question",
                ""
            ).strip()

            answer = payload.get(
                "student_answer",
                ""
            ).strip()

            if not question or not answer:

                return {
                    "error": (
                        "Both the assessment question and "
                        "student answer are required."
                    ),
                    "mastery_verified": False
                }

            prompt = f"""
You are Concept Master, an expert educational AI tutor.

Topic: {topic}
Preferred language: {language}

Question:
{question}

Student answer:
{answer}

Evaluate:

1. Correctness
2. Reasoning
3. Conceptual understanding
4. Completeness

Explain what is correct and what needs improvement.

Generate one NEW application-based question that tests
whether the student can apply the concept in a different
situation.

Do not declare mastery verified from this one answer.

Return ONLY valid JSON:

{{
    "feedback": "Detailed evaluation",
    "application_question": "New application question"
}}

Use the preferred language for all values.
"""

            try:

                result = self.get_gemini_json(prompt)

                return {
                    "feedback": result.get("feedback", ""),
                    "application_question": result.get(
                        "application_question", ""
                    ),
                    "mastery_verified": False,
                    "ai_powered": True,
                    "stage": "awaiting_application"
                }

            except Exception as error:

                print(
                    "CONCEPT MASTER ASSESSMENT ERROR:",
                    repr(error)
                )

                return {
                    "feedback": (
                        "We could not evaluate your answer right now. "
                        "Please try again."
                    ),
                    "mastery_verified": False,
                    "ai_powered": False
                }

        # ==========================================
        # MODE 4: FINAL APPLICATION ASSESSMENT
        # ==========================================

        elif mode == "assess_application":

            question = payload.get(
                "application_question",
                ""
            ).strip()

            answer = payload.get(
                "student_answer",
                ""
            ).strip()

            if not question or not answer:

                return {
                    "error": (
                        "Application question and answer "
                        "are required."
                    ),
                    "mastery_verified": False
                }

            prompt = f"""
You are Concept Master, an expert educational evaluator.

Topic: {topic}
Preferred language: {language}

Application question:
{question}

Student answer:
{answer}

Evaluate the student's independent application of the concept.

Give a score from 0 to 5:

0 = No relevant understanding.
1 = Very limited understanding.
2 = Partially correct with major gaps.
3 = Mostly correct but incomplete.
4 = Correct with sound reasoning.
5 = Fully correct with clear reasoning.

Return ONLY valid JSON:

{{
    "feedback": "Detailed evaluation",
    "score": 0,
    "correct": false,
    "reasoning_demonstrated": false
}}

Set correct to true only when the answer is substantially
correct. Set reasoning_demonstrated to true only when
the student provides meaningful reasoning.

Use the preferred language for all text.
"""

            try:

                result = self.get_gemini_json(prompt)

                score = result.get("score", 0)

                if not isinstance(score, (int, float)):
                    score = 0

                score = max(0, min(5, score))

                correct = result.get("correct") is True

                reasoning = (
                    result.get("reasoning_demonstrated") is True
                )

                # Evidence-based mastery decision
                mastery_verified = (
                    score >= 4
                    and correct
                    and reasoning
                )

                return {
                    "feedback": result.get("feedback", ""),
                    "score": score,
                    "mastery_verified": mastery_verified,
                    "ai_powered": True,
                    "stage": (
                        "mastered"
                        if mastery_verified
                        else "needs_practice"
                    ),
                    "next_step": (
                        "Excellent! You demonstrated understanding "
                        "and application of this concept."
                        if mastery_verified
                        else (
                            "Review the feedback and practise "
                            "the concepts you found difficult."
                        )
                    )
                }

            except Exception as error:

                print(
                    "CONCEPT MASTER APPLICATION ERROR:",
                    repr(error)
                )

                return {
                    "feedback": (
                        "We could not evaluate your application "
                        "answer right now. Please try again."
                    ),
                    "mastery_verified": False,
                    "ai_powered": False
                }

        # ==========================================
        # INVALID MODE
        # ==========================================

        return {
            "error": "Unsupported learning mode."
        }
