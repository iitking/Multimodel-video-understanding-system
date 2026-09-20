"""Keyword BM25 index over transcripts, OCR text, and captions."""
import re
from typing import List, Dict, Any, Optional
from rank_bm25 import BM25Plus, BM25Okapi
from src.utils.logger import logger

def tokenize(text: str) -> List[str]:
    """Simple alphanumeric tokenization with lowercasing."""
    return re.findall(r"\b\w+\b", text.lower())

class BM25Index:
    def __init__(self):
        self.doc_ids: List[str] = []
        self.payloads: List[Dict[str, Any]] = []
        self.bm25: Optional[BM25Plus] = None
        self.corpus_tokens: List[List[str]] = []

    def build_index(self, moments: List[Dict[str, Any]]):
        """Builds in-memory BM25 index from a list of moments."""
        corpus = []
        self.doc_ids = []
        self.payloads = []

        for m in moments:
            text_parts = []
            if m.get("transcript"):
                text_parts.append(m["transcript"])
            if m.get("caption"):
                text_parts.append(m["caption"])
            if m.get("ocr_text"):
                text_parts.extend(m["ocr_text"])
            if m.get("objects"):
                text_parts.extend(m["objects"])

            full_text = " ".join(text_parts)
            tokens = tokenize(full_text)
            if not tokens:
                tokens = ["<empty>"]

            corpus.append(tokens)
            self.doc_ids.append(m["id"])
            self.payloads.append(m)

        self.corpus_tokens = corpus
        if corpus:
            # BM25Plus avoids negative/zero IDFs on small corpora
            self.bm25 = BM25Plus(corpus)
            logger.info(f"Built BM25 index across {len(corpus)} documents.")
        else:
            self.bm25 = None

    def search(
        self,
        query: str,
        video_id: Optional[str] = None,
        top_k: int = 10,
    ) -> List[Dict[str, Any]]:
        """Searches BM25 index for matching moment IDs and scores."""
        if self.bm25 is None or not self.doc_ids:
            return []

        tokens = tokenize(query)
        if not tokens:
            return []

        scores = self.bm25.get_scores(tokens)
        results = []
        for i, score in enumerate(scores):
            # Check if at least one query token matches or score > 0
            has_match = any(t in self.corpus_tokens[i] for t in tokens)
            if score <= 0.0 and not has_match:
                continue

            final_score = float(score)
            if final_score <= 0.0 and has_match:
                final_score = 0.5

            payload = self.payloads[i]
            if video_id and payload.get("video_id") != video_id:
                continue

            results.append({
                "moment_id": self.doc_ids[i],
                "score": final_score,
                "payload": payload
            })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]

keyword_index = BM25Index()
