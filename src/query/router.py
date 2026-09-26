"""Query router classifying user intents and extracting temporal filters."""
import re
from typing import Dict, Any, Optional, Tuple

class QueryRouter:
    @staticmethod
    def classify_query(query: str) -> Dict[str, Any]:
        """
        Classifies query into:
        - intent: 'summary' | 'visual_detail' | 'temporal' | 'counting' | 'localization' | 'factual'
        - time_filter: Optional Tuple[float, float] (start_sec, end_sec)
        - clean_query: str without filter phrases
        """
        q = query.lower().strip()
        time_filter = QueryRouter._extract_time_filter(q)

        # 1. Summary intent
        if any(w in q for w in ["summarize", "summary", "overview", "main points", "recap", "gist", "what is this video about"]):
            return {"intent": "summary", "time_filter": time_filter, "query": query}

        # 2. Temporal intent ("before", "after", "order", "sequence", "first", "last")
        if any(w in q for w in ["before", "after", "then", "followed by", "pehle", "baad me", "sequence", "next"]):
            return {"intent": "temporal", "time_filter": time_filter, "query": query}

        # 3. Counting intent ("how many times", "count", "kitni baar")
        if any(w in q for w in ["how many times", "how often", "count", "kitni baar"]):
            return {"intent": "counting", "time_filter": time_filter, "query": query}

        # 4. Localization intent ("when did", "at what timestamp", "what time", "kis time par", "timestamp")
        if any(w in q for w in ["when did", "at what time", "timestamp", "kis minute", "kis time"]):
            return {"intent": "localization", "time_filter": time_filter, "query": query}

        # 5. Visual detail ("color", "shirt", "wearing", "slide showing", "look like", "logo", "chart", "diagram")
        if any(w in q for w in ["color", "colour", "wearing", "shirt", "visible", "look like", "logo", "screen", "slide", "whiteboard", "background"]):
            return {"intent": "visual_detail", "time_filter": time_filter, "query": query}

        # 6. Default: Factual Q&A
        return {"intent": "factual", "time_filter": time_filter, "query": query}

    @staticmethod
    def _extract_time_filter(q: str) -> Optional[Tuple[float, float]]:
        # Match "first N minutes" / "pehle N minute"
        m = re.search(r"(?:first|in the first|pehle)\s+(\d+)\s*(?:min|minute|minutes)", q)
        if m:
            minutes = float(m.group(1))
            return (0.0, minutes * 60.0)

        # Match "last N minutes"
        m = re.search(r"(?:last|aakhri)\s+(\d+)\s*(?:min|minute|minutes)", q)
        if m:
            # Will be resolved if video duration is known, placeholder end window
            minutes = float(m.group(1))
            return (-1.0, minutes * 60.0)

        # Match "between MM:SS and MM:SS" or "MM:SS to MM:SS"
        m = re.search(r"(\d{1,2}):(\d{2})\s*(?:to|-|and)\s*(\d{1,2}):(\d{2})", q)
        if m:
            t0 = float(m.group(1)) * 60 + float(m.group(2))
            t1 = float(m.group(3)) * 60 + float(m.group(4))
            return (t0, t1)

        return None

query_router = QueryRouter()
