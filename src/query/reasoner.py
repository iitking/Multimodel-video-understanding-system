"""VLM / LLM Reasoner generating evidence-grounded answers with exact citations."""
from typing import Dict, Any, List
import httpx
from src.utils.logger import logger
from src.utils.config import settings, models_config

REASONER_SYSTEM = models_config.get("prompts", {}).get("reasoner_system", (
    "You are an expert Multimodal Video Reasoner. Answer the user question based strictly "
    "on the provided video moments evidence. Include exact timestamps."
))

class VideoReasoner:
    def __init__(self):
        self.gemini_key = settings.gemini_api_key
        self.openai_key = settings.openai_api_key

    async def answer(
        self,
        query: str,
        intent: str,
        evidence: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Generates answer, citations, and confidence score.
        """
        prompt_context = evidence.get("prompt_context", "").strip()
        citations = evidence.get("citations", [])

        if not prompt_context or not citations:
            return {
                "answer": "I could not find relevant moments in this video to answer your question.",
                "citations": [],
                "confidence": 0.0,
            }

        # 1. Try Gemini API
        if self.gemini_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.gemini_key}"
                prompt = (
                    f"{REASONER_SYSTEM}\n\n"
                    f"QUESTION: {query}\n"
                    f"INTENT: {intent}\n\n"
                    f"VIDEO EVIDENCE MOMENTS:\n{prompt_context}\n\n"
                    "Provide a direct, accurate answer. Refer explicitly to the relevant timestamp(s)."
                )
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(url, json={"contents": [{"parts": [{"text": prompt}]}]})
                    if resp.status_code == 200:
                        data = resp.json()
                        ans = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                        return {
                            "answer": ans,
                            "citations": citations[:3],
                            "confidence": 0.92,
                        }
            except Exception as e:
                logger.warning(f"Gemini reasoning failed: {e}")

        # 2. Try OpenAI API
        if self.openai_key:
            try:
                url = "https://api.openai.com/v1/chat/completions"
                headers = {"Authorization": f"Bearer {self.openai_key}"}
                prompt = f"QUESTION: {query}\n\nVIDEO EVIDENCE:\n{prompt_context}"
                payload = {
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": REASONER_SYSTEM},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.2
                }
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(url, headers=headers, json=payload)
                    if resp.status_code == 200:
                        ans = resp.json()["choices"][0]["message"]["content"].strip()
                        return {
                            "answer": ans,
                            "citations": citations[:3],
                            "confidence": 0.90,
                        }
            except Exception as e:
                logger.warning(f"OpenAI reasoning failed: {e}")

        # 3. Deterministic rule-based synthesis fallback
        top_citation = citations[0]
        ts = top_citation.get("timestamp_str", "")
        t_text = top_citation.get("transcript", "")
        c_text = top_citation.get("caption", "")
        ocr_text = ", ".join(top_citation.get("ocr", []))

        evidence_summary_parts = []
        if t_text:
            evidence_summary_parts.append(f"the speaker mentions: \"{t_text}\"")
        if ocr_text:
            evidence_summary_parts.append(f"the on-screen slide displays: {ocr_text}")
        if c_text:
            evidence_summary_parts.append(f"the scene shows: {c_text}")

        evidence_str = "; ".join(evidence_summary_parts) if evidence_summary_parts else "relevant visual and audio cues are present"
        ans = f"Around {ts}, {evidence_str}."

        return {
            "answer": ans,
            "citations": citations[:3],
            "confidence": 0.85,
        }

video_reasoner = VideoReasoner()
