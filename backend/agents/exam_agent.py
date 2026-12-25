import os
import json
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from .base import BaseAgent

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

QUESTIONS = [
    {"id": 1, "subject": "Physics", "topic": "Current Electricity", "difficulty": "Easy", "question": "The SI unit of electric current is:", "options": ["Volt", "Ampere", "Ohm", "Watt"], "answer": 1, "explanation": "Electric current is the rate of flow of electric charge. Its SI unit is ampere (A)."},
    {"id": 2, "subject": "Physics", "topic": "Current Electricity", "difficulty": "Medium", "question": "If 10 C of charge flows in 2 s, the current is:", "options": ["2 A", "5 A", "10 A", "20 A"], "answer": 1, "explanation": "I = Q/t = 10/2 = 5 A."},
    {"id": 3, "subject": "Mathematics", "topic": "Quadratic Equations", "difficulty": "Easy", "question": "The sum of roots of ax² + bx + c = 0 is:", "options": ["c/a", "-c/a", "-b/a", "b/a"], "answer": 2, "explanation": "For ax² + bx + c = 0, the sum of roots is -b/a."},
    {"id": 4, "subject": "Mathematics", "topic": "Quadratic Equations", "difficulty": "Medium", "question": "The discriminant of ax² + bx + c = 0 is:", "options": ["b² - 4ac", "b² + 4ac", "4ac - b²", "-b² - 4ac"], "answer": 0, "explanation": "The discriminant is D = b² - 4ac and determines the nature of roots."},
    {"id": 5, "subject": "Chemistry", "topic": "Atomic Structure", "difficulty": "Easy", "question": "The maximum number of electrons in the first shell is:", "options": ["2", "8", "18", "32"], "answer": 0, "explanation": "Using 2n² with n=1, the first shell holds a maximum of 2 electrons."},
]

class ExamAgent(BaseAgent):
    name = "Exam Arena"
    def __init__(self):
        # The test being taken (single-learner prototype).
        self.active = []

    def generate(self, topic, difficulty, count, language):
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = f"""
Write {count} multiple-choice questions.
Topic: {topic}
Difficulty: {difficulty}
Language: {language}
Each question has exactly 4 options and exactly one correct answer.
Check every answer and calculation before responding.
Return ONLY a JSON array:
[{{"question": "...", "options": ["...", "...", "...", "..."],
   "answer": 0, "explanation": "..."}}]
"answer" is the index (0 to 3) of the correct option.
"""
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config={"response_mime_type": "application/json"}
        )

        questions = []
        for item in json.loads(response.text):
            if (len(item["options"]) != 4
                    or item["answer"] not in (0, 1, 2, 3)):
                continue
            questions.append({
                "id": len(questions) + 1,
                "subject": "AI generated",
                "topic": topic,
                "difficulty": difficulty,
                "question": str(item["question"]),
                "options": [str(o) for o in item["options"]],
                "answer": item["answer"],
                "explanation": str(item["explanation"])
            })

        if not questions:
            raise ValueError("No valid questions returned.")

        return questions[:count]

    def run(self, payload, learner):
        action = payload.get("action", "questions")
        if action == "questions":
            topic = str(payload.get("topic", "")).strip()[:120]
            difficulty = payload.get("difficulty", "Medium")
            try:
                count = max(3, min(10, int(payload.get("count", 5))))
            except (TypeError, ValueError):
                count = 5

            self.active = QUESTIONS
            notice = "Showing the built-in demo questions."

            if topic and GEMINI_API_KEY:
                try:
                    self.active = self.generate(
                        topic, difficulty, count,
                        learner.get("preferred_language", "English")
                    )
                    notice = "AI-generated questions. Verify anything that looks wrong."
                except Exception as error:
                    print("EXAM GENERATION ERROR:", repr(error))
                    notice = "AI generation failed, so these are demo questions on other topics."

            return {
                "notice": notice,
                "questions": [
                    {k: v for k, v in q.items() if k not in ("answer", "explanation")}
                    for q in self.active
                ]
            }

        if not self.active:
            raise ValueError("This test has expired. Please start a new one.")

        answers = payload.get("answers", {})
        details, score = [], 0
        for q in self.active:
            selected = answers.get(str(q["id"]))
            correct = selected == q["answer"]
            score += int(correct)
            details.append({"question_id": q["id"], "question": q["question"], "topic": q["topic"], "selected": selected, "correct_answer": q["answer"], "is_correct": correct, "explanation": q["explanation"], "confidence": payload.get("confidence", {}).get(str(q["id"])), "student_answer": q["options"][selected] if selected is not None else ""})
        return {"score": score, "total": len(self.active), "percentage": round(score/len(self.active)*100), "details": details}