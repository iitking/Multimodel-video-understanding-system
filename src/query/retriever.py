"""Hybrid multimodal retrieval fusing BM25, Text vectors, and Visual vectors with RRF."""
from typing import List, Dict, Any, Optional, Tuple
from src.utils.logger import logger
from src.utils.config import pipeline_config
from src.indexing.embedder import embedder
from src.indexing.vector_store import vector_store
from src.indexing.keyword_index import keyword_index

def rrf(rank_lists: List[List[str]], weights: List[float], k: int = 60) -> List[Tuple[str, float]]:
    """
    Reciprocal Rank Fusion across multiple ranked lists.
    rank_lists: list of [doc_id1, doc_id2, ...]
    """
    scores: Dict[str, float] = {}
    for list_idx, ranks in enumerate(rank_lists):
        w = weights[list_idx] if list_idx < len(weights) else 1.0
        for rank, doc_id in enumerate(ranks):
            scores[doc_id] = scores.get(doc_id, 0.0) + w * (1.0 / (k + rank + 1))
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)

class HybridRetriever:
    def __init__(self):
        self.cfg = pipeline_config.get("retrieval", {})
        self.top_k = self.cfg.get("top_k", 10)
        self.rrf_k = self.cfg.get("rrf_k", 60)
        w = self.cfg.get("weights", {})
        self.w_bm25 = float(w.get("bm25", 0.25))
        self.w_text = float(w.get("text_vector", 0.45))
        self.w_visual = float(w.get("visual_vector", 0.30))

    def retrieve(
        self,
        query: str,
        video_id: Optional[str] = None,
        time_filter: Optional[Tuple[float, float]] = None,
        top_k: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Runs BM25, text vector, and visual vector search, then merges with RRF.
        """
        k = top_k or self.top_k

        # 1. BM25 Search
        bm25_results = keyword_index.search(query, video_id=video_id, top_k=k * 2)
        bm25_ids = [r["moment_id"] for r in bm25_results]
        moment_map = {r["moment_id"]: r["payload"] for r in bm25_results}

        # 2. Text Vector Search
        q_text_vec = embedder.embed_text(query).tolist()
        text_vec_results = vector_store.search_text(q_text_vec, video_id=video_id, top_k=k * 2)
        text_ids = []
        for hit in text_vec_results:
            m_id = hit["payload"].get("moment_id") or hit["payload"].get("id")
            if m_id:
                text_ids.append(m_id)
                if m_id not in moment_map:
                    moment_map[m_id] = hit["payload"]

        # 3. Visual Vector Search
        # Embed text query into visual space (using text embedder / multi-modal alignment)
        q_vis_vec = embedder.embed_text(query)
        # Pad or slice to visual dim if needed
        if len(q_vis_vec) < embedder.visual_dim:
            pad = [0.0] * (embedder.visual_dim - len(q_vis_vec))
            vis_search_vec = q_text_vec + pad
        else:
            vis_search_vec = q_text_vec[:embedder.visual_dim]

        visual_results = vector_store.search_visual(vis_search_vec, video_id=video_id, top_k=k * 2)
        visual_ids = []
        for hit in visual_results:
            m_id = hit["payload"].get("moment_id") or hit["payload"].get("id")
            if m_id:
                visual_ids.append(m_id)
                if m_id not in moment_map:
                    moment_map[m_id] = hit["payload"]

        # 4. RRF Fusion
        ranked_lists = [bm25_ids, text_ids, visual_ids]
        weights = [self.w_bm25, self.w_text, self.w_visual]
        fused = rrf(ranked_lists, weights, k=self.rrf_k)

        # 5. Filter and Assemble candidates
        candidates = []
        for doc_id, score in fused:
            payload = moment_map.get(doc_id)
            if not payload:
                continue

            t_start = payload.get("t_start", 0.0)
            t_end = payload.get("t_end", 0.0)

            # Apply temporal filter
            if time_filter:
                f_start, f_end = time_filter
                if f_start >= 0 and (t_end < f_start or t_start > f_end):
                    continue

            modalities = []
            if doc_id in bm25_ids:
                modalities.append("keyword (BM25)")
            if doc_id in text_ids:
                modalities.append("text vector")
            if doc_id in visual_ids:
                modalities.append("visual vector")

            candidates.append({
                "moment_id": doc_id,
                "score": round(score, 4),
                "modalities": modalities,
                "payload": payload,
                "t_start": t_start,
                "t_end": t_end,
            })

            if len(candidates) >= k:
                break

        logger.info(f"Retrieved {len(candidates)} fused moments for query: '{query}'")
        return candidates

hybrid_retriever = HybridRetriever()
