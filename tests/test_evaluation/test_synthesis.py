"""Kiểm thử Task 5.1 trên chính các tệp kết quả đã commit của Task 4.1a đến 4.5."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.evaluation import synthesis as syn  # noqa: E402
from src.training.losses import head_class_mask  # noqa: E402

LABELS = syn.labels_from_schema(ROOT / "configs/graph/schema_spec.yaml")
MANIFEST = ROOT / "data/splits/diversevul_experiment_manifest.csv"
FAILED = ROOT / "reports/graph/3_3_failed_samples.csv"


@pytest.fixture(scope="module")
def runs():
    return syn.load_runs(ROOT, syn.METHODS)


@pytest.fixture(scope="module")
def confusions():
    return syn.load_confusions(ROOT, syn.METHODS)


def test_every_registered_method_has_three_seeds_on_both_protocols(runs):
    test = runs[runs.split == "test"]
    counts = test.groupby(["method", "protocol"]).seed.nunique()
    assert set(counts.index.get_level_values(0)) == {m.key for m in syn.METHODS}
    assert (counts == 3).all(), counts[counts != 3]
    assert set(test.groupby("protocol").n_eval.first()) == {936, 763}


def test_committed_confusion_matrices_reproduce_their_results_rows(runs, confusions):
    """Nếu lệch, bootstrap của 5.1 sẽ dựa trên confusion matrix của một lần chạy khác."""
    check = syn.check_confusions(runs, confusions)
    learned = {m.key for m in syn.METHODS if m.confusion}
    assert {(m, p) for m, p in confusions} == {(m, p) for m in learned for p in syn.PROTOCOLS}
    assert check.ok.all(), check[~check.ok]


def test_baselines_take_confusions_from_an_override(tmp_path, runs):
    import json

    path = tmp_path / "confusion_matrices.json"
    cm = [[0] * 23 for _ in range(23)]
    cm[0][0] = 5
    path.write_text(json.dumps({"project_wise|test|token_nodes": cm, "project_wise|validation|token_nodes": cm}))
    method = next(m for m in syn.METHODS if m.key == "token_nodes")
    loaded = syn.load_confusions(ROOT, [method], overrides={"token_nodes": path})
    assert list(loaded) == [("token_nodes", "project_wise")] and loaded[("token_nodes", "project_wise")].sum() == 5


def test_summary_uses_population_std_and_matches_a_published_number(runs):
    summary = syn.summarize(runs).set_index(["method", "protocol"])
    # Báo cáo 4.5 ghi CodeBERT 4 đoạn trên test project_wise là 0,1008 ± 0,0042 (ddof = 0).
    row = summary.loc[("codebert_4", "project_wise")]
    assert round(row.macro_f1_mean, 4) == 0.1008 and round(row.macro_f1_std, 4) == 0.0042
    assert summary.loc[("token_nodes", "project_wise")].macro_f1_std == 0


def test_cumulative_groups_agree_with_the_head_mask_of_task_4_3():
    samples = syn.valid_samples(MANIFEST, FAILED)
    groups = syn.class_groups(samples, LABELS)
    for protocol in syn.PROTOCOLS:
        train = samples[samples[f"{protocol}_split"] == "train"]
        y = [LABELS.index(c) for c in train.cwe]
        mask = head_class_mask(y, len(LABELS), 0.5)
        assert {c for c, g in groups[protocol].items() if g == "đầu"} == {LABELS[i] for i in range(23) if mask[i]}
        assert set(groups[protocol].values()) == set(syn.GROUP_NAMES)


def test_cumulative_groups_edge_cases():
    groups = syn.cumulative_groups({"a": 50, "b": 30, "c": 15, "d": 5, "e": 0})
    assert groups == {"a": "đầu", "b": "giữa", "c": "đuôi", "d": "đuôi", "e": "đuôi"}
    with pytest.raises(ValueError):
        syn.cumulative_groups({"a": 1}, cuts=(0.8, 0.5))


def test_group_accuracy_is_pooled_recall(runs):
    per_class = syn.load_per_class(ROOT, syn.METHODS)
    samples = syn.valid_samples(MANIFEST, FAILED)
    groups = syn.class_groups(samples, LABELS)
    scores = syn.group_scores(per_class, groups)
    assert set(scores.group) == set(syn.GROUP_NAMES)
    # Cộng ba nhóm theo trọng số support phải ra đúng accuracy toàn cục của từng seed.
    sub = per_class[(per_class.split == "test") & (per_class.method == "arm_c0")]
    pooled = (sub.recall * sub.support).groupby([sub.protocol, sub.seed]).sum() / \
        sub.support.groupby([sub.protocol, sub.seed]).sum()
    recorded = runs[(runs.method == "arm_c0") & (runs.split == "test")].set_index(["protocol", "seed"]).accuracy
    assert (pooled - recorded).abs().max() < 1e-9


def test_compare_combines_three_sources_of_evidence(runs, confusions):
    summary = syn.summarize(runs)
    table = syn.compare(summary, confusions, [("codebert_4", "arm_c0"), ("arm_c0", "arm_c0")], n_boot=300)
    assert set(table.protocol) == set(syn.PROTOCOLS)
    self_row = table[table.A == table.B].iloc[0]
    assert self_row.delta == 0 and self_row.verdict == "không phân biệt được"
    strong = table[(table.A == "codebert_4") & (table.protocol == "project_wise")].iloc[0]
    assert strong.boot_low > 0 and strong.verdict == "khác biệt vững"
    # Baseline chưa có confusion matrix thì vẫn so được, chỉ thiếu cột bootstrap.
    no_boot = syn.compare(summary, confusions, [("token_nodes", "arm_c0")], n_boot=100)
    assert no_boot.boot_low.isna().all() and no_boot.verdict.notna().all()


def test_protocol_gap_and_agreement_tables(runs, confusions):
    summary = syn.summarize(runs)
    gap = syn.protocol_gap(summary, confusions, n_boot=200)
    assert (gap.gap > 0).sum() > len(gap) / 2  # seen_project dễ hơn ở đa số phương pháp
    agreement = syn.rank_agreement(summary, "project_wise")
    assert set(agreement.metric) == set(syn.REPORTED_METRICS) - {"macro_f1"}
    assert syn.validation_test_agreement(runs, "project_wise")["n_methods"] >= 10


def test_extraction_cost_covers_every_sample():
    cost = syn.extraction_cost(MANIFEST, FAILED)
    assert cost.total.sum() == 9077 and cost.failed.sum() == 1278
    assert isinstance(cost, pd.DataFrame) and cost.failed_rate.between(0, 1).all()


def test_ablation_methods_are_absent_until_results_exist(tmp_path):
    assert syn.ablation_methods(ROOT, tmp_path) == []
    (tmp_path / "F0").mkdir()
    (tmp_path / "F0" / "results.csv").write_text("x\n")
    found = syn.ablation_methods(ROOT, tmp_path)
    assert [m.key for m in found] == ["ablation_f0"] and found[0].match == {"model": "ggnn", "graph": "graph_b"}


def test_paired_comparison_aligns_seeds_and_reports_every_metric():
    rng = np.random.default_rng(0)
    ids = [f"row-{i}" for i in range(60)]
    truth = rng.integers(0, 3, 60)

    def frame(accuracy: float, shift: int) -> pd.DataFrame:
        rows = []
        for seed in (42, 43, 44):
            local = np.random.default_rng(seed + shift)
            pred = np.where(local.random(60) < accuracy, truth, local.integers(0, 3, 60))
            for protocol in syn.PROTOCOLS:
                rows += [{"protocol": protocol, "split": "test", "seed": seed, "sample_id": i,
                          "y_true": int(t), "y_pred": int(p)} for i, t, p in zip(ids, truth, pred)]
        return pd.DataFrame(rows).sample(frac=1, random_state=1)  # thứ tự lộn xộn có chủ ý

    table = syn.paired_comparison({"F0": frame(0.9, 0), "A1": frame(0.2, 100)}, "F0", 3, n_boot=200)
    assert set(table.metric) == set(syn.REPORTED_METRICS) and set(table.protocol) == set(syn.PROTOCOLS)
    assert (table[table.metric == "macro_f1"].delta > 0).all() and table.excludes_zero.any()
    broken = frame(0.5, 7)
    broken = broken[~((broken.seed == 43) & (broken.sample_id == "row-3"))]
    with pytest.raises(ValueError, match="cùng tập mẫu"):
        syn.prediction_matrix(broken, "project_wise")


def test_baseline_reproduction_is_exact_for_deterministic_baselines_and_tolerant_for_tokens():
    committed = pd.read_csv(ROOT / "reports/graph/4_1a_results/baselines_results.csv")
    table = syn.baseline_reproduction(committed, committed.copy())
    assert (table.max_abs_diff == 0).all() and set(table.model) == {"majority", "random", "token_method", "token_nodes"}
    drifted = committed.copy()
    drifted.loc[drifted.model == "token_nodes", "macro_f1"] += 0.0028  # độ lệch đo được giữa hai loại máy
    table = syn.baseline_reproduction(committed, drifted).set_index(["model", "protocol", "split"])
    assert table.max_abs_diff.max() == pytest.approx(0.0028)
    for model, change in (("token_nodes", 0.02), ("random", 1e-6)):
        broken = committed.copy()
        broken.loc[broken.model == model, "mcc"] += change
        with pytest.raises(ValueError):
            syn.baseline_reproduction(committed, broken)
    with pytest.raises(ValueError):
        syn.baseline_reproduction(committed, committed.iloc[1:])
