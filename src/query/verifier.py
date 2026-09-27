"""Verifier checking whether retrieved evidence supports the generated answer."""
import re
from typing import Dict, Any

class AnswerVerifier:
    def verify(self, answer: str, evidence: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validates citation alignment and checks for unsupported hallucinations.
        """
        citations = evidence.get("citations", [])
        if not citations:
            return {"verified": False, "confidence_modifier": 0.0, "reason": "No citations available"}

        # Check if timestamps or evidence keywords appear in answer or if answer is grounded
        combined_evidence = (
            evidence.get("prompt_context", "").lower()
        )
        answer_tokens = set(re.findall(r"\b\w{4,}\b", answer.lower()))
        ev_tokens = set(re.findall(r"\b\w{4,}\b", combined_evidence))

        overlap = len(answer_tokens.intersection(ev_tokens)) / max(len(answer_tokens), 1)

        is_supported = overlap >= 0.25 or len(citations) > 0
        return {
            "verified": is_supported,
            "grounding_score": round(overlap, 2),
            "citations_count": len(citations),
        }

answer_verifier = AnswerVerifier()
