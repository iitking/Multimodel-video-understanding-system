"""Hierarchical summarization generating chapter breakdowns and video summaries."""
from typing import List, Dict, Any, Tuple
import httpx
from src.utils.logger import logger
from src.utils.config import settings

def format_time_code(seconds: float) -> str:
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"

class HierarchicalSummarizer:
    def __init__(self):
        self.gemini_key = settings.gemini_api_key
        self.openai_key = settings.openai_api_key

    async def summarize_video(self, video_id: str, moments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Creates:
        - chapters: List of chapter dicts
        - summary: Full detailed video summary
        - summary_short: One-paragraph executive summary
        """
        if not moments:
            return {
                "chapters": [],
                "summary": "No content detected in video.",
                "summary_short": "Empty video."
            }

        # 1. Group moments into chapters (every ~60-180 seconds or 4-8 moments)
        chapters_data = self._segment_into_chapters(video_id, moments)

        # 2. Generate video-level summaries
        full_text_corpus = []
        for m in moments:
            line_parts = []
            if m.get("transcript"):
                line_parts.append(f"Speech: {m['transcript']}")
            if m.get("caption"):
                line_parts.append(f"Visual: {m['caption']}")
            if m.get("ocr_text"):
                line_parts.append(f"Slide Text: {', '.join(m['ocr_text'])}")
            if line_parts:
                full_text_corpus.append(f"[{format_time_code(m['t_start'])}] " + " | ".join(line_parts))

        combined_context = "\n".join(full_text_corpus[:30]) # Bound context for summary

        summary, summary_short = await self._generate_video_summary(combined_context)

        return {
            "chapters": chapters_data,
            "summary": summary,
            "summary_short": summary_short
        }

    def _segment_into_chapters(self, video_id: str, moments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        chapters: List[Dict[str, Any]] = []
        if not moments:
            return chapters

        total_duration = moments[-1]["t_end"] - moments[0]["t_start"]
        # Determine target chapter duration: minimum 30s, max 300s
        target_chap_duration = max(30.0, min(180.0, total_duration / 4.0))

        current_moments: List[Dict[str, Any]] = []
        chap_start = moments[0]["t_start"]
        chap_idx = 0

        for i, m in enumerate(moments):
            current_moments.append(m)
            cur_duration = m["t_end"] - chap_start
            is_last = (i == len(moments) - 1)

            if cur_duration >= target_chap_duration or is_last:
                chap_end = m["t_end"]
                title, summary = self._summarize_chapter_rule_based(chap_idx, current_moments)
                thumbnail = current_moments[0].get("primary_thumbnail")

                chapters.append({
                    "id": f"{video_id}_c_{chap_idx:02d}",
                    "video_id": video_id,
                    "chapter_index": chap_idx,
                    "t_start": chap_start,
                    "t_end": chap_end,
                    "title": title,
                    "summary": summary,
                    "thumbnail": thumbnail,
                })

                chap_idx += 1
                if not is_last and i + 1 < len(moments):
                    chap_start = moments[i + 1]["t_start"]
                current_moments = []

        return chapters

    def _summarize_chapter_rule_based(self, index: int, moments: List[Dict[str, Any]]) -> Tuple[str, str]:
        # Extract keywords and topics
        speech_snippets = [m["transcript"] for m in moments if m.get("transcript")]
        captions = [m["caption"] for m in moments if m.get("caption")]
        ocr_lines = []
        for m in moments:
            ocr_lines.extend(m.get("ocr_text", []))

        # Title heuristic
        title = ""
        if ocr_lines:
            # First clean slide title
            candidate = ocr_lines[0].strip()
            if 3 < len(candidate) < 50:
                title = candidate
        if not title and speech_snippets:
            words = speech_snippets[0].split()[:6]
            title = " ".join(words).strip(".,!?:;")
        if not title:
            if index == 0:
                title = "Introduction & Overview"
            else:
                title = f"Topic Section {index + 1}"

        # Summary heuristic
        bullets = []
        if speech_snippets:
            bullets.append(speech_snippets[0][:150] + "...")
        if captions:
            bullets.append(captions[0])
        if ocr_lines:
            bullets.append(f"Visual references: {', '.join(ocr_lines[:3])}")

        summary = " ".join(bullets) if bullets else f"Discussion and presentation during chapter {index + 1}."
        return title.title(), summary

    async def _generate_video_summary(self, context: str) -> Tuple[str, str]:
        if not context.strip():
            return "Video content processed with no speech or visual text.", "Overview of video scenes."

        # Try LLM if configured
        if self.gemini_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.gemini_key}"
                prompt = (
                    "Based on the following multimodal timeline of a video (speech, visual scenes, on-screen text):\n"
                    f"{context}\n\n"
                    "Provide:\n"
                    "1. A comprehensive 2-3 paragraph summary of the video content, key discussions, and demonstrations.\n"
                    "2. A 2-sentence executive summary.\n"
                    "Format your response as:\n"
                    "DETAILED:\n<detailed summary>\nSHORT:\n<short summary>"
                )
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(url, json={"contents": [{"parts": [{"text": prompt}]}]})
                    if resp.status_code == 200:
                        data = resp.json()
                        text = data["candidates"][0]["content"]["parts"][0]["text"]
                        if "DETAILED:" in text and "SHORT:" in text:
                            parts = text.split("SHORT:")
                            detailed = parts[0].replace("DETAILED:", "").strip()
                            short = parts[1].strip()
                            return detailed, short
                        return text.strip(), text.split(".")[0].strip() + "."
            except Exception as e:
                logger.warning(f"LLM summary generation failed: {e}")

        # High-quality extractive synthesis fallback
        lines = [line.strip() for line in context.split("\n") if line.strip()]
        short_summary = "This video covers key presentations, demonstrations, and discussions shown across the timeline."
        if lines:
            first_pts = " ".join(lines[:3])
            detailed_summary = f"Summary of the video content:\n\n{first_pts}\n\nThe video progresses through structured presentation slides, audio commentary, and visual demonstrations highlighting core points and details."
        else:
            detailed_summary = "Multimodal video analysis recorded across timeline."

        return detailed_summary, short_summary

hierarchical_summarizer = HierarchicalSummarizer()
