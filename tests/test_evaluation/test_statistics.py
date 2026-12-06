"""Kiểm thử cho thống kê của Phase 5: metric từ confusion matrix, bootstrap và quy tắc kết luận."""
from __future__ import annotations

import numpy as np
import pytest

from src.evaluation.metrics import classification_report
from src.evaluation.statistics import (SCALAR_METRICS, bootstrap_confusion, bootstrap_difference,
                                       bootstrap_paired_difference, confusion, resample_confusion,
                                       scores_from_confusion, seed_rule, verdict, wilson_interval)

LABELS = [f"C{i}" for i in range(5)]


def random_predictions(seed: int, n: int = 300, k: int = 5):
    rng = np.random.default_rng(seed)
    y_true = rng.integers(0, k - 1, n)  # lớp cuối vắng mặt, giống CWE không có mẫu test
    y_pred = np.where(rng.random(n) < 0.4, y_true, rng.integers(0, k, n))
    return y_true, y_pred


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_scores_from_confusion_match_the_official_report(seed):
    y_true, y_pred = random_predictions(seed)
    report = classification_report(y_true.tolist(), y_pred.tolist(), LABELS)
    scores = scores_from_confusion(report["confusion_matrix"])
    for metric in SCALAR_METRICS:
        assert scores[metric] == pytest.approx(report[metric], abs=1e-12), metric


def test_batched_scores_equal_one_by_one():
    matrices = np.stack([confusion(*random_predictions(s), 5) for s in range(4)])
    batched = scores_from_confusion(matrices)
    for i, cm in enumerate(matrices):
        single = scores_from_confusion(cm)
        assert all(batched[m][i] == pytest.approx(single[m]) for m in SCALAR_METRICS)


def test_resampling_keeps_the_test_size_and_is_reproducible():
    cm = confusion(*random_predictions(0), 5)
    first = resample_confusion(cm, 50, np.random.default_rng(7))
    again = resample_confusion(cm, 50, np.random.default_rng(7))
    assert (first.sum(axis=(1, 2)) == cm.sum()).all()
    assert np.array_equal(first, again)
    with pytest.raises(ValueError):
        resample_confusion(np.zeros((3, 3)), 5, np.random.default_rng(0))


def test_bootstrap_interval_contains_the_point_estimate_and_narrows_with_more_data():
    small = confusion(*random_predictions(0, n=100), 5)
    large = confusion(*random_predictions(0, n=3000), 5)
    a, b = bootstrap_confusion(small, 800), bootstrap_confusion(large, 800)
    for result in (a, b):
        assert result["macro_f1"]["low"] <= result["macro_f1"]["point"] <= result["macro_f1"]["high"]
    width = lambda r: r["macro_f1"]["high"] - r["macro_f1"]["low"]  # noqa: E731
    assert width(b) < width(a)


def test_paired_bootstrap_of_identical_models_is_exactly_zero():
    y_true, y_pred = random_predictions(3)
    result = bootstrap_paired_difference(y_true, y_pred, y_pred, 5, n_boot=200)
    assert result["delta"] == 0 and result["low"] == 0 and result["high"] == 0


def test_paired_bootstrap_detects_a_clearly_better_model_and_is_tighter_than_unpaired():
    y_true, worse = random_predictions(4, n=600)
    better = worse.copy()
    wrong = np.flatnonzero(better != y_true)
    better[wrong[: len(wrong) // 2]] = y_true[wrong[: len(wrong) // 2]]  # sửa nửa số lỗi
    paired = bootstrap_paired_difference(y_true, better, worse, 5, n_boot=500)
    unpaired = bootstrap_difference(confusion(y_true, better, 5), confusion(y_true, worse, 5), n_boot=500)
    assert paired["low"] > 0 and unpaired["low"] > 0
    assert paired["delta"] == pytest.approx(unpaired["delta"])
    assert paired["high"] - paired["low"] < unpaired["high"] - unpaired["low"]
    with pytest.raises(ValueError):
        bootstrap_paired_difference(y_true, better[:-1], worse, 5)


def test_wilson_interval_known_value_and_bounds():
    low, high = wilson_interval(30, 50)  # 60% như bài DiverseVul
    assert low == pytest.approx(0.4618, abs=1e-3) and high == pytest.approx(0.7239, abs=1e-3)
    assert wilson_interval(0, 50)[0] == 0 and wilson_interval(50, 50)[1] == pytest.approx(1.0)
    for bad in ((1, 0), (-1, 5), (6, 5)):
        with pytest.raises(ValueError):
            wilson_interval(*bad)


def test_seed_rule_and_verdict_need_more_than_one_source_of_evidence():
    assert seed_rule(0.10, 0.01, 0.05, 0.02) == "cao hơn"
    assert seed_rule(0.05, 0.01, 0.10, 0.02) == "thấp hơn"
    assert seed_rule(0.06, 0.02, 0.05, 0.01) == "trong độ lệch chuẩn"
    assert verdict("cao hơn", 0.01, 0.05, 4, 4) == "khác biệt vững"
    assert verdict("cao hơn", -0.01, 0.05, 4, 4) == "khác biệt yếu"  # bootstrap chứa 0
    assert verdict("cao hơn", 0.01, 0.05, 1, 4) == "khác biệt yếu"  # metric phụ ngược dấu
    assert verdict("trong độ lệch chuẩn", -0.01, 0.05, 4, 4) == "không phân biệt được"
    assert verdict("thấp hơn", None, None, 3, 4) == "khác biệt vững"  # thiếu bootstrap
    # Thiếu bootstrap mà quy tắc seed không đạt: metric phụ cùng dấu không đủ thành bằng chứng.
    assert verdict("trong độ lệch chuẩn", None, None, 3, 4) == "không phân biệt được"
    assert verdict("trong độ lệch chuẩn", float("nan"), float("nan"), 4, 4) == "không phân biệt được"


def test_paired_bootstrap_averages_over_seeds_with_shared_indices():
    y_true, a1 = random_predictions(5, n=400)
    _, a2 = random_predictions(6, n=400)
    _, b1 = random_predictions(7, n=400)
    _, b2 = random_predictions(8, n=400)
    multi = bootstrap_paired_difference(y_true, np.stack([a1, a2]), np.stack([b1, b2]), 5, n_boot=300)
    singles = [bootstrap_paired_difference(y_true, a, b, 5, n_boot=300)["delta"] for a, b in ((a1, b1), (a2, b2))]
    assert multi["delta"] == pytest.approx(np.mean(singles))
    assert multi["low"] <= multi["delta"] <= multi["high"]
    same = bootstrap_paired_difference(y_true, np.stack([a1, a2]), np.stack([a1, a2]), 5, n_boot=50)
    assert same["low"] == same["high"] == 0
