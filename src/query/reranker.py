"""Cross-modal reranker scoring retrieved moments against the user question."""
import re
from typing import List, Dict, Any

class MomentReranker:
    def rerank(self, query: str, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not candidates:
            return []

        query_tokens = set(re.findall(r"\b\w+\b", query.lower()))
        if not query_tokens:
            return candidates

        reranked = []
        for cand in candidates:
            payload = cand.get("payload", {})
            text_corpus = (
                payload.get("transcript", "") + " " +
                payload.get("caption", "") + " " +
                " ".join(payload.get("ocr_text", [])) + " " +
                " ".join(payload.get("objects", []))
            ).lower()

            # Exact token match overlap
            doc_tokens = set(re.findall(r"\b\w+\b", text_corpus))
            overlap = len(query_tokens.intersection(doc_tokens)) / max(len(query_tokens), 1)

            # Combine initial retrieval RRF score with lexical overlap boost
            base_score = cand.get("score", 0.0)
            final_score = base_score * 0.5 + overlap * 0.5

            reranked.append({
                **cand,
                "rerank_score": round(final_score, 4),
                "token_overlap": round(overlap, 2)
            })

        reranked.sort(key=lambda x: x["rerank_score"], reverse=True)
        return reranked

moment_reranker = MomentReranker()
