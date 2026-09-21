"""Unit tests for indexing, BM25, and hybrid retrieval with RRF."""
import pytest
from src.indexing.keyword_index import BM25Index
from src.query.retriever import rrf
from src.query.router import query_router

def test_rrf():
    list1 = ["doc_a", "doc_b", "doc_c"]
    list2 = ["doc_b", "doc_a", "doc_d"]
    weights = [1.0, 1.0]
    fused = rrf([list1, list2], weights, k=60)
    top_doc = fused[0][0]
    assert top_doc in ["doc_a", "doc_b"]

def test_bm25_index():
    index = BM25Index()
    moments = [
        {"id": "m1", "transcript": "Discussion on Q3 revenue growth", "caption": "Chart", "ocr_text": ["$4.2M"]},
        {"id": "m2", "transcript": "Deep dive into model architectures", "caption": "Diagram", "ocr_text": ["Whisper"]},
    ]
    index.build_index(moments)
    hits = index.search("revenue")
    assert len(hits) >= 1
    assert hits[0]["moment_id"] == "m1"

def test_query_router():
    c1 = query_router.classify_query("Summarize this video")
    assert c1["intent"] == "summary"

    c2 = query_router.classify_query("What color was the speaker's shirt?")
    assert c2["intent"] == "visual_detail"

    c3 = query_router.classify_query("What happened in the first 5 minutes?")
    assert c3["time_filter"] == (0.0, 300.0)
