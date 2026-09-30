"""Evaluation metrics: Temporal IoU, Recall@K, Citation Precision, and Hallucination Check."""
from typing import List, Tuple, Set
import re

def compute_temporal_iou(pred_range: Tuple[float, float], gt_range: Tuple[float, float]) -> float:
    """Computes Intersection over Union (IoU) between predicted and ground truth timestamp intervals."""
    p_start, p_end = pred_range
    g_start, g_end = gt_range

    inter_start = max(p_start, g_start)
    inter_end = min(p_end, g_end)
    intersection = max(0.0, inter_end - inter_start)

    union = max(p_end, g_end) - min(p_start, g_start)
    if union <= 0.0:
        return 0.0
    return intersection / union

def compute_recall_at_k(retrieved_moments: List[Tuple[float, float]], gt_range: Tuple[float, float], iou_threshold: float = 0.3) -> float:
    """Checks if any retrieved moment in top-K overlaps with ground truth above the threshold."""
    for m in retrieved_moments:
        if compute_temporal_iou(m, gt_range) >= iou_threshold:
            return 1.0
    return 0.0

def compute_citation_precision(citations: List[Tuple[float, float]], gt_range: Tuple[float, float], iou_threshold: float = 0.2) -> float:
    """Proportion of cited timestamps that overlap ground truth window."""
    if not citations:
        return 0.0
    valid = sum(1 for c in citations if compute_temporal_iou(c, gt_range) >= iou_threshold)
    return valid / len(citations)

def compute_token_f1(pred: str, gt: str) -> float:
    """Computes unigram token F1 score between predicted answer and ground truth answer."""
    p_tokens = set(re.findall(r"\b\w+\b", pred.lower()))
    g_tokens = set(re.findall(r"\b\w+\b", gt.lower()))

    if not p_tokens or not g_tokens:
        return 0.0

    common = p_tokens.intersection(g_tokens)
    if not common:
        return 0.0

    precision = len(common) / len(p_tokens)
    recall = len(common) / len(g_tokens)
    return 2 * (precision * recall) / (precision + recall)
