"""Unit tests for retrieval overlap metric (no Qdrant / models required)."""

from app.services.eval_metrics import interval_overlap_ratio, is_hit


def test_full_cover_is_hit():
    assert is_hit(0, 20, 8, 18, threshold=0.5) is True
    assert interval_overlap_ratio(0, 20, 8, 18) == 1.0


def test_partial_cover_above_threshold():
    # GT [10,20] len=10; pred [12,20] covers 8/10 = 0.8
    assert is_hit(12, 20, 10, 20, threshold=0.5) is True


def test_partial_cover_below_threshold():
    # GT [10,20] len=10; pred [18,22] covers 2/10 = 0.2
    assert is_hit(18, 22, 10, 20, threshold=0.5) is False


def test_no_overlap():
    assert is_hit(0, 5, 10, 20, threshold=0.5) is False
    assert interval_overlap_ratio(0, 5, 10, 20) == 0.0


def test_invalid_intervals():
    assert interval_overlap_ratio(10, 5, 0, 10) == 0.0
    assert is_hit(10, 5, 0, 10) is False
