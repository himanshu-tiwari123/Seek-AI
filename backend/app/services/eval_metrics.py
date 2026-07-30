"""Retrieval quality helpers — overlap metric used by the eval harness."""

from __future__ import annotations


def interval_overlap_ratio(
    pred_start: float,
    pred_end: float,
    gt_start: float,
    gt_end: float,
) -> float:
    """
    Fraction of the ground-truth interval covered by the prediction.
    Returns 0.0 if either interval is empty/invalid.
    """
    if pred_end < pred_start or gt_end <= gt_start:
        return 0.0
    intersection = max(0.0, min(pred_end, gt_end) - max(pred_start, gt_start))
    gt_len = gt_end - gt_start
    return intersection / gt_len


def is_hit(
    pred_start: float,
    pred_end: float,
    gt_start: float,
    gt_end: float,
    *,
    threshold: float = 0.5,
) -> bool:
    """True when prediction covers >= threshold of the ground-truth window."""
    return interval_overlap_ratio(pred_start, pred_end, gt_start, gt_end) >= threshold
