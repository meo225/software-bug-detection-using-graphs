"""Kiểm thử phân tích lỗi của Task 5.2."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.evaluation import error_analysis as ea  # noqa: E402
from src.evaluation.synthesis import labels_from_schema, valid_samples  # noqa: E402

LABELS = labels_from_schema(ROOT / "configs/graph/schema_spec.yaml")
SAMPLES = valid_samples(ROOT / "data/splits/diversevul_experiment_manifest.csv",
                        ROOT / "reports/graph/3_3_failed_samples.csv")


def test_families_partition_exactly_the_23_labels():
    members = [cwe for items in ea.CWE_FAMILIES.values() for cwe in items]
    assert sorted(members) == sorted(LABELS) and len(members) == len(set(members))
    assert set(ea.MEMORY_FAMILIES) <= set(ea.CWE_FAMILIES)
    with pytest.raises(KeyError):
        ea.family_of("CWE-79")


def test_family_lift_is_one_when_predictions_ignore_the_truth():
    rows = np.arange(1, 24, dtype=float)
    cols = np.arange(23, 0, -1, dtype=float)
    independent = np.outer(rows, cols)  # dự đoán độc lập với nhãn thật
    result = ea.family_confusion(independent, LABELS)
    assert result["lift"] == pytest.approx(1.0)


def test_family_lift_exceeds_one_when_errors_stay_inside_a_family():
    cm = np.eye(23, dtype=int) * 5
    a, b = LABELS.index("CWE-125"), LABELS.index("CWE-787")
    c = LABELS.index("CWE-20")
    cm[a, b] = cm[b, a] = 10  # nhầm trong họ bộ đệm
    cm[a, c] = 2  # nhầm sang họ khác
    result = ea.family_confusion(cm, LABELS)
    assert result["n_errors"] == 22 and result["within_family_errors"] == 20
    assert result["lift"] > 1
    pairs = ea.confusion_pairs(cm, LABELS, top_k=2)
    assert list(pairs["count"]) == [10, 10] and pairs.same_family.all()
    family = ea.family_matrix(cm, LABELS)
    assert family.values.sum() == cm.sum() and family.loc["bộ đệm", "bộ đệm"] == 20 + 4 * 5


def test_graph_profile_counts_each_edge_type():
    item = {"sample_id": "row-1", "x_type": torch.zeros(5, dtype=torch.long),
            "edge_type": torch.tensor([0, 0, 1, 2, 2, 2]), "is_oversized": True}
    row = ea.graph_profile([item]).iloc[0]
    assert (row.n_nodes, row.n_ast, row.n_cfg, row.n_data_dep, row.n_edges) == (5, 2, 1, 3, 6)
    assert row.oversized


def test_binned_accuracy_and_calibration():
    frame = pd.DataFrame({"size": range(100), "correct": [i >= 50 for i in range(100)],
                          "p_true": np.linspace(0, 1, 100)})
    table = ea.binned_accuracy(frame, "size", bins=4)
    assert table.n.sum() == 100 and list(table.accuracy) == [0, 0, 1, 1]
    perfect = np.repeat([0.25, 0.75], 400)
    outcome = np.concatenate([np.arange(400) < 100, np.arange(400) < 300])
    ece, bins = ea.calibration(perfect, outcome)
    assert ece == pytest.approx(0.0) and bins.n.sum() == 800
    over, _ = ea.calibration(np.full(100, 0.9), np.zeros(100, dtype=bool))
    assert over == pytest.approx(0.9)
    assert ea.top_k_accuracy([1, 2, 3, 5], 3) == 0.75


def test_seed_agreement_counts_correct_seeds_per_sample():
    predictions = pd.DataFrame({"protocol": "project_wise", "sample_id": ["a"] * 3 + ["b"] * 3,
                                "seed": [42, 43, 44] * 2, "y_true": [1] * 6, "y_pred": [1, 1, 0, 2, 3, 2],
                                "p_true": [0.5] * 6})
    table = ea.seed_agreement(predictions).set_index("sample_id")
    assert table.loc["a"].n_correct == 2 and table.loc["b"].n_correct == 0
    assert table.loc["b"].n_distinct_pred == 2


def test_audit_sample_is_reproducible_and_independent_of_predictions():
    first = ea.select_audit_sample(SAMPLES)
    again = ea.select_audit_sample(SAMPLES)
    assert list(first.sample_id) == list(again.sample_id) and len(first) == 50
    assert (first.project_wise_split == "test").all()
    committed = pd.read_csv(ROOT / "reports/experiments/5_2_results/label_audit/label_audit_sheet.csv")
    assert sorted(committed.sample_id) == sorted(first.sample_id), "Bảng đã commit phải đúng mẫu do hàm chọn"
    with pytest.raises(ValueError):
        ea.select_audit_sample(SAMPLES.head(10))


def test_summarize_audit_reports_wilson_intervals_and_usable_labels():
    sheet = pd.DataFrame({"verdict": ["correct"] * 6 + ["irrelevant"] * 3 + ["spread", None],
                          "cwe_match": ["yes"] * 5 + ["no"] + ["na"] * 4 + [None]})
    table = ea.summarize_audit(sheet).set_index("kết luận")
    assert table.n.sum() - table.loc["Nhãn dùng được: có lỗ hổng và đúng CWE"].n == 10
    assert table.loc[ea.AUDIT_VERDICTS["correct"]].n == 6
    assert table.loc["Nhãn dùng được: có lỗ hổng và đúng CWE"].n == 5
    assert (table.wilson_low <= table["tỷ lệ"]).all() and (table["tỷ lệ"] <= table.wilson_high).all()
    with pytest.raises(ValueError):
        ea.summarize_audit(pd.DataFrame({"verdict": ["maybe"], "cwe_match": ["yes"]}))
    assert ea.summarize_audit(pd.DataFrame({"verdict": [None], "cwe_match": [None]})).empty


def test_project_concentration_and_functions_per_commit():
    table = ea.project_concentration(SAMPLES, "project_wise")
    assert len(table) == 23 and table.top_project_share.between(0, 1).all()
    assert table.train_n.sum() == 6101
    per_commit = ea.functions_per_commit(SAMPLES)
    assert len(per_commit) == len(SAMPLES) and per_commit.min() >= 1


def test_coarse_families_split_memory_from_the_rest():
    assert set(ea.COARSE_FAMILIES) == {"bộ nhớ", "khác"}
    assert sorted(ea.COARSE_FAMILIES["bộ nhớ"] + ea.COARSE_FAMILIES["khác"]) == sorted(LABELS)
    assert "CWE-787" in ea.COARSE_FAMILIES["bộ nhớ"] and "CWE-20" in ea.COARSE_FAMILIES["khác"]
