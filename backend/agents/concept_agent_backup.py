from .base import BaseAgent

LESSONS = {
 "current electricity": "Electric current is the rate at which electric charge flows. Formula: I = Q/t, where I is current in ampere, Q is charge in coulomb and t is time in seconds. Example: 10 coulombs passing in 2 seconds gives 5 amperes.",
 "quadratic equations": "A quadratic equation has the form ax² + bx + c = 0, where a is not zero. The sum of roots is -b/a, product is c/a, and discriminant is b² - 4ac.",
 "atomic structure": "An atom contains a nucleus with protons and neutrons, and electrons occupy regions around it. The maximum number of electrons in shell n is given by 2n² in the basic shell model."
}
class ConceptAgent(BaseAgent):
    name = "Concept Master"
    def run(self, payload, learner):
        topic = payload.get("topic", "").strip()
        mode = payload.get("mode", "teach")
        key = topic.lower()
        lesson = next((v for k,v in LESSONS.items() if k in key or key in k), None)
        if not topic: return {"error": "Please enter a topic."}
        if mode == "teach_back":
            explanation = payload.get("student_explanation", "").strip()
            if not explanation: return {"feedback": "Write your explanation in your own words first."}
            quality = "You have made an attempt. Check whether your explanation includes the definition, the key relationship or formula, and one example."
            if len(explanation.split()) < 8: quality = "Your explanation is a useful start, but it is too brief to verify mastery. Add the main idea, explain why it works, and give an example."
            return {"feedback": quality, "next_step": "Try explaining the concept again, then solve a new question without looking at the lesson.", "mastery_verified": False}
        return {"topic": topic, "lesson": lesson or f"Let's learn {topic}. Start by identifying its definition, the key principle or formula, and a simple example. Then explain it back in your own words. This starter lesson can be expanded with Gemini and verified study material.", "question": f"In your own words, what is the most important idea behind {topic}?"}
