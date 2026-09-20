"""Qdrant Vector Store interface for multimodal moment and frame indexing."""
from pathlib import Path
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from src.utils.logger import logger
from src.utils.config import settings, pipeline_config
from src.indexing.embedder import TEXT_DIM, VISUAL_DIM

TEXT_COLLECTION = pipeline_config.get("indexing", {}).get("qdrant", {}).get("text_collection", "mvu_moments_text")
VISUAL_COLLECTION = pipeline_config.get("indexing", {}).get("qdrant", {}).get("visual_collection", "mvu_moments_visual")

class VectorStore:
    def __init__(self):
        self.client = self._init_client()
        self._ensure_collections()

    def _init_client(self) -> QdrantClient:
        if settings.qdrant_url == "local":
            q_path = Path(settings.qdrant_path).resolve()
            q_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"Connecting to embedded Qdrant at: {q_path}")
            return QdrantClient(path=str(q_path))
        else:
            logger.info(f"Connecting to remote Qdrant at: {settings.qdrant_url}")
            return QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)

    def _ensure_collections(self):
        try:
            # Text collection
            collections = [c.name for c in self.client.get_collections().collections]
            if TEXT_COLLECTION not in collections:
                logger.info(f"Creating Qdrant collection: {TEXT_COLLECTION} (dim: {TEXT_DIM})")
                self.client.create_collection(
                    collection_name=TEXT_COLLECTION,
                    vectors_config=qmodels.VectorParams(size=TEXT_DIM, distance=qmodels.Distance.COSINE),
                )
            if VISUAL_COLLECTION not in collections:
                logger.info(f"Creating Qdrant collection: {VISUAL_COLLECTION} (dim: {VISUAL_DIM})")
                self.client.create_collection(
                    collection_name=VISUAL_COLLECTION,
                    vectors_config=qmodels.VectorParams(size=VISUAL_DIM, distance=qmodels.Distance.COSINE),
                )
        except Exception as e:
            logger.warning(f"Error ensuring Qdrant collections: {e}")

    def upsert_moments_text(self, points: List[Dict[str, Any]]):
        """
        Upserts text vectors for moments.
        Each point: {
            "id": point_id (int or uuid),
            "vector": list[float],
            "payload": {video_id, moment_id, t_start, t_end, text, ...}
        }
        """
        if not points:
            return
        qpoints = [
            qmodels.PointStruct(
                id=p["id"],
                vector=p["vector"],
                payload=p["payload"]
            )
            for p in points
        ]
        self.client.upsert(collection_name=TEXT_COLLECTION, points=qpoints)

    def upsert_moments_visual(self, points: List[Dict[str, Any]]):
        """Upserts visual frame vectors for moments."""
        if not points:
            return
        qpoints = [
            qmodels.PointStruct(
                id=p["id"],
                vector=p["vector"],
                payload=p["payload"]
            )
            for p in points
        ]
        self.client.upsert(collection_name=VISUAL_COLLECTION, points=qpoints)

    def search_text(
        self,
        query_vector: List[float],
        video_id: Optional[str] = None,
        top_k: int = 10,
    ) -> List[Dict[str, Any]]:
        """Performs cosine similarity search on the text collection."""
        query_filter = None
        if video_id:
            query_filter = qmodels.Filter(
                must=[qmodels.FieldCondition(key="video_id", match=qmodels.MatchValue(value=video_id))]
            )

        try:
            results = self.client.query_points(
                collection_name=TEXT_COLLECTION,
                query=query_vector,
                query_filter=query_filter,
                limit=top_k,
            )
            return [
                {
                    "id": hit.id,
                    "score": float(hit.score),
                    "payload": hit.payload
                }
                for hit in results.points
            ]
        except Exception as e:
            logger.warning(f"Error during Qdrant text search: {e}")
            return []

    def search_visual(
        self,
        query_vector: List[float],
        video_id: Optional[str] = None,
        top_k: int = 10,
    ) -> List[Dict[str, Any]]:
        """Performs cosine similarity search on the visual collection."""
        query_filter = None
        if video_id:
            query_filter = qmodels.Filter(
                must=[qmodels.FieldCondition(key="video_id", match=qmodels.MatchValue(value=video_id))]
            )

        try:
            results = self.client.query_points(
                collection_name=VISUAL_COLLECTION,
                query=query_vector,
                query_filter=query_filter,
                limit=top_k,
            )
            return [
                {
                    "id": hit.id,
                    "score": float(hit.score),
                    "payload": hit.payload
                }
                for hit in results.points
            ]
        except Exception as e:
            logger.warning(f"Error during Qdrant visual search: {e}")
            return []

    def delete_video_points(self, video_id: str):
        """Removes all indexed points belonging to a specific video."""
        for coll in [TEXT_COLLECTION, VISUAL_COLLECTION]:
            try:
                self.client.delete(
                    collection_name=coll,
                    points_selector=qmodels.FilterSelector(
                        filter=qmodels.Filter(
                            must=[qmodels.FieldCondition(key="video_id", match=qmodels.MatchValue(value=video_id))]
                        )
                    )
                )
            except Exception as e:
                logger.warning(f"Error deleting points for video {video_id} in {coll}: {e}")

vector_store = VectorStore()
