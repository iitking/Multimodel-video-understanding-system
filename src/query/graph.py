"""Agentic query execution graph orchestrating classification, retrieval, reranking, reasoning, and verification."""
from typing import Dict, Any, Optional
from src.utils.logger import logger
from src.query.router import query_router
from src.query.retriever import hybrid_retriever
from src.query.reranker import moment_reranker
from src.query.evidence import evidence_assembler
from src.query.reasoner import video_reasoner
from src.query.verifier import answer_verifier

class VideoQAGraph:
    async def run(self, query: str, video_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Executes the agentic video question answering pipeline.
        """
        logger.info(f"Agentic QA started for query: '{query}' (video_id: {video_id})")

        # Ensure keyword index is populated if starting a fresh process
        from src.indexing.keyword_index import keyword_index
        if keyword_index.bm25 is None and video_id:
            try:
                from src.db.session import AsyncSessionLocal
                from src.db.repository import VideoRepository
                async with AsyncSessionLocal() as session:
                    repo = VideoRepository(session)
                    moments = await repo.get_moments_by_video(video_id)
                    if moments:
                        m_dicts = [{
                            "id": m.id,
                            "video_id": m.video_id,
                            "t_start": m.t_start,
                            "t_end": m.t_end,
                            "transcript": m.transcript,
                            "caption": m.caption,
                            "ocr_text": m.ocr_text or [],
                            "objects": m.objects or [],
                            "keyframes": m.keyframes or [],
                            "primary_thumbnail": m.primary_thumbnail,
                        } for m in moments]
                        keyword_index.build_index(m_dicts)
            except Exception as e:
                logger.warning(f"Error pre-populating keyword index: {e}")

        # Step 1: Classify Query & Extract Filters
        classification = query_router.classify_query(query)
        intent = classification["intent"]
        time_filter = classification["time_filter"]

        # Step 2: Hybrid Retrieval
        candidates = hybrid_retriever.retrieve(
            query=query,
            video_id=video_id,
            time_filter=time_filter,
            top_k=8,
        )

        if not candidates and time_filter:
            # If temporal filter was too restrictive, retry without filter
            logger.info("Retrying retrieval without temporal filter...")
            candidates = hybrid_retriever.retrieve(
                query=query,
                video_id=video_id,
                time_filter=None,
                top_k=5,
            )

        # Step 3: Rerank
        reranked = moment_reranker.rerank(query, candidates)

        # Step 4: Assemble Evidence
        evidence = evidence_assembler.assemble(reranked[:4])

        # Step 5: VLM/LLM Reasoner
        reasoning_res = await video_reasoner.answer(
            query=query,
            intent=intent,
            evidence=evidence,
        )

        # Step 6: Verify
        verification = answer_verifier.verify(reasoning_res["answer"], evidence)
        confidence = reasoning_res.get("confidence", 0.8)
        if not verification["verified"]:
            confidence = max(0.2, confidence - 0.3)

        return {
            "answer": reasoning_res["answer"],
            "citations": reasoning_res["citations"],
            "confidence": round(confidence, 2),
            "intent": intent,
            "verification": verification,
        }

video_qa_graph = VideoQAGraph()
