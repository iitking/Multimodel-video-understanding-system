"""Evidence assembly formatting retrieved moments into structured evidence packets."""
from typing import List, Dict, Any

def format_timestamp(sec: float) -> str:
    m = int(sec // 60)
    s = int(sec % 60)
    return f"{m:02d}:{s:02d}"

class EvidenceAssembler:
    def assemble(self, moments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Builds:
        - prompt_context: formatted text for the reasoning model
        - citations: structured list for the API response / UI chips
        """
        context_lines: List[str] = []
        citations: List[Dict[str, Any]] = []

        for m in moments:
            payload = m.get("payload", {})
            t_start = payload.get("t_start", m.get("t_start", 0.0))
            t_end = payload.get("t_end", m.get("t_end", 0.0))
            time_str = f"{format_timestamp(t_start)} - {format_timestamp(t_end)}"

            details: List[str] = []
            ev_types: List[str] = []

            transcript = payload.get("transcript", "").strip()
            if transcript:
                speakers = ", ".join(payload.get("speakers", ["Speaker"]))
                details.append(f"[{speakers}]: \"{transcript}\"")
                ev_types.append("transcript")

            caption = payload.get("caption", "").strip()
            if caption:
                details.append(f"Scene: {caption}")
                ev_types.append("visual")

            ocr = payload.get("ocr_text", [])
            if ocr:
                details.append(f"On-Screen Slide/Text: {', '.join(ocr)}")
                ev_types.append("ocr")

            context_lines.append(f"Moment [{time_str}] (Score: {m.get('rerank_score', m.get('score', 0))}):\n" + "\n".join(details))

            thumbnail = payload.get("primary_thumbnail")
            keyframes = payload.get("keyframes", [])
            if not thumbnail and keyframes:
                thumbnail = keyframes[0]

            citations.append({
                "moment_id": m.get("moment_id"),
                "t_start": round(t_start, 2),
                "t_end": round(t_end, 2),
                "timestamp_str": time_str,
                "type": "+".join(ev_types) if ev_types else "moment",
                "thumbnail": thumbnail,
                "transcript": transcript,
                "caption": caption,
                "ocr": ocr,
            })

        return {
            "prompt_context": "\n\n".join(context_lines),
            "citations": citations
        }

evidence_assembler = EvidenceAssembler()
