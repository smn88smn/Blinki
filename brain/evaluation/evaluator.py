class Evaluator:
    def review_candidate(self, candidate, evidence=None):
        return {"status": "needs_human_review",
                "reason": "نسخه پایه برای تأیید دانش به ارزیابی انسانی نیاز دارد.",
                "evidence_provided": bool(evidence)}
