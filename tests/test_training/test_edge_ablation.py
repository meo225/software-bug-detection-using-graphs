"""Kiểm thử cho Task 5.3: bốn nhánh ablation loại cạnh và việc lưu prediction từng mẫu."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest
import torch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import train_gnn as cli  # noqa: E402
from src.evaluation.metrics import classification_report  # noqa: E402
from src.models.gnn import collate, filter_edge_types  # noqa: E402
from src.training import edge_ablation as ablation  # noqa: E402
from src.training import paper_experiments  # noqa: E402
from src.training.gnn_trainer import run_training  # noqa: E402


def graph(index: int, label: int, nodes: int = 6) -> dict:
    return {"sample_id": f"row-{index}", "x_type": torch.randint(1, 3, (nodes,)),
            "x_tok": torch.randint(0, 4, (nodes, 2)), "x_rel": torch.linspace(0, 1, nodes),
            "edge_index": torch.tensor([[0, 1, 2, 3, 0, 4], [1, 2, 3, 4, 5, 5]]),
            "edge_type": torch.tensor([0, 1, 2, 0, 1, 2]), "y": torch.tensor([label]),
            "is_oversized": False}


@pytest.fixture
def processed(tmp_path):
    root = tmp_path / "processed"
    for protocol in ablation.PROTOCOLS:
        (root / protocol).mkdir(parents=True)
        (root / protocol / "vocab.json").write_text(json.dumps(
            {"node_type": {"<PAD>": 0, "a": 1, "b": 2}, "token": {"<PAD>": 0, "a": 1, "b": 2, "c": 3}, "k": 2}))
        for offset, split in enumerate(("train", "validation", "test")):
            torch.save([graph(offset * 100 + i, i % 2) for i in range(8)], root / protocol / f"graph_b_{split}.pt")
    return root


def run_arm(monkeypatch, processed, out: Path, arm: str) -> dict:
    monkeypatch.setattr(sys, "argv", [
        "train_gnn.py", "--processed-dir", str(processed), "--out-dir", str(out),
        "--models", ablation.SCOPE[0], "--graphs", ablation.SCOPE[1],
        "--protocols", *ablation.PROTOCOLS, "--seeds", *map(str, ablation.SEEDS),
        "--config-id", arm, "--save-predictions", *ablation.arm_arguments(arm)])
    assert cli.main() == 0
    return ablation.validate_arm(out, arm)


def test_arms_form_a_two_by_two_design_on_the_frozen_control_configuration():
    control = paper_experiments.arm_configuration("C0")
    for arm, kept in ablation.ARMS.items():
        configuration = ablation.arm_configuration(arm)
        assert {k: v for k, v in configuration.items() if k != "edge_types"} == control
        assert configuration["edge_types"] == kept and 0 in kept, "AST luôn được giữ"
        assert arm in ablation.ARM_LABELS and arm in ablation.ARM_HYPOTHESES
    combos = {(1 in kept, 2 in kept) for kept in ablation.ARMS.values()}
    assert combos == {(True, True), (False, True), (True, False), (False, False)}
    with pytest.raises(ValueError):
        ablation.arm_configuration("Z9")


def test_arm_arguments_parse_into_the_registered_configuration(monkeypatch, tmp_path):
    for arm, kept in ablation.ARMS.items():
        monkeypatch.setattr(sys, "argv", ["train_gnn.py", "--processed-dir", str(tmp_path),
                                          "--out-dir", str(tmp_path / "o"), *ablation.arm_arguments(arm)])
        args = cli.parse_args()
        assert tuple(args.edge_types) == kept and args.num_layers == 2 and args.loss == "weighted_ce"


def test_edge_filter_removes_only_the_dropped_types():
    item = graph(0, 0)
    for kept in ablation.ARMS.values():
        filtered = filter_edge_types(item, kept)
        assert set(filtered["edge_type"].tolist()) == set(kept)
        assert filtered["x_type"] is item["x_type"]  # node giữ nguyên
        batch = collate([filtered])
        assert batch["src"].shape[0] == 2 * filtered["edge_type"].shape[0]


def test_predictions_follow_input_order_and_reproduce_the_report():
    data = [graph(i, i % 3) for i in range(10)]
    out = run_training(data, data, data, "ggnn", 3, 4, ["A", "B", "C"], seed=1, dim=8, num_layers=2,
                       batch_size=3, max_epochs=2, patience=2, device=torch.device("cpu"),
                       log=lambda *_: None, return_predictions=True)
    for split in ("validation", "test"):
        records = out["predictions"][split]
        assert [r["sample_id"] for r in records] == [g["sample_id"] for g in data]
        report = classification_report([r["y_true"] for r in records], [r["y_pred"] for r in records],
                                       ["A", "B", "C"])
        assert report["macro_f1"] == out["reports"][split]["macro_f1"]
        for r in records:
            assert 0 <= r["p_true"] <= r["p_pred"] <= 1
            assert (r["rank_true"] == 1) == (r["y_true"] == r["y_pred"]) or r["p_true"] == r["p_pred"]
    plain = run_training(data, data, data, "ggnn", 3, 4, ["A", "B", "C"], seed=1, dim=8, num_layers=2,
                         batch_size=3, max_epochs=2, patience=2, device=torch.device("cpu"), log=lambda *_: None)
    assert "predictions" not in plain and plain["history"] == out["history"]


def test_every_arm_runs_end_to_end_and_validates(monkeypatch, processed, tmp_path):
    metas = {arm: run_arm(monkeypatch, processed, tmp_path / arm, arm) for arm in ablation.ARMS}
    assert metas["A3"]["arguments"]["edge_types"] == [0]
    assert all(m["predictions_sha256"] for m in metas.values())
    with (tmp_path / "F0" / "predictions.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    expected = len(ablation.PROTOCOLS) * len(ablation.SEEDS) * 2 * 8  # 2 split × 8 mẫu
    assert len(rows) == expected and {r["split"] for r in rows} == {"validation", "test"}
    with pytest.raises(ValueError, match="loại cạnh"):
        ablation.validate_arm(tmp_path / "A1", "A2")  # kết quả A1 không được nhận là A2


def test_save_predictions_is_refused_with_frozen_selection(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "argv", ["train_gnn.py", "--processed-dir", str(tmp_path), "--out-dir",
                                      str(tmp_path / "o"), "--frozen-selection", str(tmp_path / "f.json"),
                                      "--save-predictions"])
    with pytest.raises(SystemExit):
        cli.parse_args()
