"""Kiểm thử ba notebook Phase 5: hợp lệ, chưa chạy, ghim commit, và mọi ô chạy được trên dữ liệu giả.

Các ô huấn luyện được nối vào ``scripts/train_gnn.py`` thật qua ``run_script`` giả, trên graph tí hon,
nên lỗi của notebook lộ ra ở đây thay vì giữa một phiên GPU trên Kaggle.
"""
from __future__ import annotations

import ast
import json
import re
import shutil
import sys
from pathlib import Path

import nbformat
import pandas as pd
import pytest
import torch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import train_gnn as cli  # noqa: E402
from src.evaluation import synthesis as syn  # noqa: E402

NOTEBOOKS = {name: ROOT / "notebooks" / f"{name}.ipynb"
             for name in ("5_1_evaluation", "5_2_error_analysis", "5_3_edge_ablation")}
BRANCH = "feature/5_1-5_3_evaluation_error_ablation"
LABELS = syn.labels_from_schema(ROOT / "configs/graph/schema_spec.yaml")
SAMPLES = syn.valid_samples(ROOT / "data/splits/diversevul_experiment_manifest.csv",
                            ROOT / "reports/graph/3_3_failed_samples.csv")


def code_cells(name: str) -> list[str]:
    notebook = nbformat.read(NOTEBOOKS[name], as_version=4)
    return [c.source for c in notebook.cells if c.cell_type == "code"]


@pytest.mark.parametrize("name", list(NOTEBOOKS))
def test_notebook_is_valid_unexecuted_and_pinned(name):
    notebook = nbformat.read(NOTEBOOKS[name], as_version=4)
    nbformat.validate(notebook)
    assert notebook.cells[0].cell_type == "markdown"
    for heading in ("**Mục đích**", "**Đầu vào**", "**Đầu ra**", "**Máy chạy**"):
        assert heading in notebook.cells[0].source
    for cell in notebook.cells:
        if cell.cell_type == "code":
            assert cell.execution_count is None and not cell.outputs
            ast.parse(cell.source)
    text = "\n".join(code_cells(name))
    assert f'APPROVED_BRANCH = "{BRANCH}"' in text
    assert re.search(r'APPROVED_COMMIT = "[0-9a-f]{40}"', text)
    assert "class GNNClassifier" not in text and "def run_training" not in text


@pytest.mark.parametrize("name", ["5_2_error_analysis", "5_3_edge_ablation"])
def test_disabled_gpu_notebooks_touch_nothing(monkeypatch, name):
    def forbidden(*args, **kwargs):
        pytest.fail("Khi tắt, notebook không được chạm vào Git, GPU, dữ liệu hay subprocess")
    for attribute in ("run", "Popen", "check_output"):
        monkeypatch.setattr(__import__("subprocess"), attribute, forbidden)
    namespace = {}
    for source in code_cells(name):
        exec(compile(source.replace("RUN_EXPERIMENTS = True", "RUN_EXPERIMENTS = False"), "<nb>", "exec"), namespace)
    assert not namespace["ACTIVE"]


def test_evaluation_notebook_runs_end_to_end_on_committed_results(tmp_path):
    import matplotlib
    matplotlib.use("Agg")
    cells = code_cells("5_1_evaluation")
    namespace = {}
    exec(compile(cells[0], "<nb>", "exec"), namespace)
    namespace.update(REPO_DIR=ROOT, OUT_DIR=tmp_path / "out", N_BOOT=50, ON_KAGGLE=False, SUBMISSION_DIR=None)
    for source in cells[1:]:
        exec(compile(source, "<nb>", "exec"), namespace)
    produced = {p.name for p in (tmp_path / "out").iterdir()}
    assert {"master_table.csv", "rq1_vs_baselines.csv", "rq2_graph_pairs.csv", "rq3_protocol_gap.csv",
            "rq4_groups.csv", "rq4_per_cwe.csv", "forest_macro_f1.png", "run_info.json"} <= produced
    master = pd.read_csv(tmp_path / "out" / "master_table.csv")
    assert len(master) == 2 * (len(syn.METHODS) + len(syn.ablation_methods(ROOT)))


def tiny_graph(sample_id: str, label: int, nodes: int = 5) -> dict:
    return {"sample_id": sample_id, "x_type": torch.randint(1, 3, (nodes,)),
            "x_tok": torch.randint(0, 4, (nodes, 2)), "x_rel": torch.linspace(0, 1, nodes),
            "edge_index": torch.tensor([[0, 1, 2, 3, 0], [1, 2, 3, 4, 4]]),
            "edge_type": torch.tensor([0, 1, 2, 0, 2]), "y": torch.tensor([label]),
            "is_oversized": nodes > 6}


@pytest.fixture
def processed(tmp_path):
    """Dữ liệu giả cùng tên mẫu thật: test dùng đúng sample_id của tập test để ghép được metadata."""
    root = tmp_path / "processed"
    for protocol in syn.PROTOCOLS:
        (root / protocol).mkdir(parents=True)
        (root / protocol / "vocab.json").write_text(json.dumps(
            {"node_type": {"<PAD>": 0, "a": 1, "b": 2}, "token": {"<PAD>": 0, "a": 1, "b": 2, "c": 3}, "k": 2}))
        test = SAMPLES[SAMPLES[f"{protocol}_split"] == "test"]
        parts = {"train": [tiny_graph(f"row-tr{i}", i % 3) for i in range(9)],
                 "validation": [tiny_graph(f"row-va{i}", i % 3) for i in range(6)],
                 "test": [tiny_graph(s, LABELS.index(c), 5 + i % 3) for i, (s, c) in
                          enumerate(zip(test.sample_id, test.cwe))]}
        for split, items in parts.items():
            for graph in ("graph_a", "graph_b"):
                stored = items if graph == "graph_b" else [
                    {**g, "edge_index": g["edge_index"][:, g["edge_type"] == 0],
                     "edge_type": g["edge_type"][g["edge_type"] == 0]} for g in items]
                torch.save(stored, root / protocol / f"{graph}_{split}.pt")
    return root


def train_stub(monkeypatch, tmp_path):
    def run_script(script, arguments, log_path):
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text("stub", encoding="utf-8")
        if script == "scripts/train_gnn.py":
            monkeypatch.setattr(sys, "argv", ["train_gnn.py", *arguments])
            assert cli.main() == 0
            return
        assert script == "scripts/run_baselines_4_1a.py" and "--save-predictions" in arguments
        out = Path(arguments[arguments.index("--out-dir") + 1])
        out.mkdir(parents=True)
        shutil.copy(ROOT / "reports/graph/4_1a_results/baselines_results.csv", out / "results.csv")
        rows = []
        for protocol in syn.PROTOCOLS:
            test = SAMPLES[SAMPLES[f"{protocol}_split"] == "test"]
            rows += [{"protocol": protocol, "split": "test", "model": "token_nodes", "seed": 42, "sample_id": s,
                      "y_true": LABELS.index(c), "y_pred": LABELS.index(c) if i % 4 == 0 else 0}
                     for i, (s, c) in enumerate(zip(test.sample_id, test.cwe))]
        pd.DataFrame(rows).to_csv(out / "predictions.csv", index=False)
    return run_script


def run_gpu_notebook(name, monkeypatch, processed, tmp_path, extra):
    import matplotlib
    matplotlib.use("Agg")
    cells = code_cells(name)
    namespace = {}
    exec(compile(cells[0].replace("RUN_EXPERIMENTS = True", "RUN_EXPERIMENTS = False"), "<nb>", "exec"), namespace)
    from src.graph.processed import ids_hash, load_schema
    from src.training.gcn_tuning import code_identity
    namespace.update(ACTIVE=False, RUN_EXPERIMENTS=True, REPO_DIR=ROOT, PROCESSED=processed,
                     OUT_DIR=tmp_path / "out", READ_ROOT=tmp_path / "out", FIG_DIR=tmp_path / "fig",
                     SUBMISSION_DIR=tmp_path / "submission", DATASET_ID="unspecified", torch=torch,
                     ids_hash=ids_hash, load_schema=load_schema, code_identity=code_identity,
                     run_script=train_stub(monkeypatch, tmp_path), syn=syn, **extra)
    return cells, namespace


def test_edge_ablation_notebook_runs_every_cell_on_tiny_graphs(monkeypatch, processed, tmp_path):
    from src.evaluation import error_analysis as ea
    from src.evaluation.statistics import seed_rule, verdict
    from src.training import edge_ablation as arms
    cells, namespace = run_gpu_notebook("5_3_edge_ablation", monkeypatch, processed, tmp_path,
                                        dict(arms=arms, ea=ea, seed_rule=seed_rule, verdict=verdict, N_BOOT=50))
    # Ô kiểm tra cạnh chạy với ACTIVE bật, rồi mọi ô thực nghiệm và phân tích phía sau.
    edge_cell = next(i for i, c in enumerate(cells) if "EDGE_PROFILE = {}" in c)
    exec(compile(cells[edge_cell].replace("if ACTIVE:", "if True:"), "<nb>", "exec"), namespace)
    assert namespace["EDGE_PROFILE"]["project_wise"]["A3_same_as_graph_a"] == "936/936"
    for source in cells[edge_cell + 1:]:
        exec(compile(source, "<nb>", "exec"), namespace)
    figures = {p.name for p in (tmp_path / "fig").iterdir()}
    assert {"arm_summary.csv", "effect_vs_f0.csv", "paired_bootstrap.csv", "factorial_effects.csv",
            "group_scores.csv", "family_delta_f1.csv", "cost.csv", "effect_test_macro_f1.png",
            "paired_bootstrap.png", "per_cwe_delta.png"} <= figures
    effects = pd.read_csv(tmp_path / "fig" / "effect_vs_f0.csv")
    assert len(effects) == 6 and effects["kết luận"].notna().all()
    assert (tmp_path / "submission" / "arms" / "F0" / "predictions.csv").is_file()
    assert (tmp_path / "submission.zip").is_file()


def test_error_analysis_notebook_runs_every_cell_on_tiny_graphs(monkeypatch, processed, tmp_path):
    from src.evaluation import error_analysis as ea
    from src.evaluation.statistics import confusion, per_class_f1, scores_from_confusion
    from src.training import paper_experiments
    cells, namespace = run_gpu_notebook(
        "5_2_error_analysis", monkeypatch, processed, tmp_path,
        dict(ea=ea, paper_experiments=paper_experiments, confusion=confusion, per_class_f1=per_class_f1,
             scores_from_confusion=scores_from_confusion, AUDIT_SHEET=None))
    graphs_cell = next(i for i, c in enumerate(cells) if "PROFILE = pd.concat" in c)
    fake_input = tmp_path / "input" / "joern" / "graph_a"
    fake_input.mkdir(parents=True)
    (fake_input / "row-1.json").write_text("{}")
    source = cells[graphs_cell].replace("if ACTIVE:", "if True:")
    source = source.replace('Path("/kaggle/input")', f"Path(r'{tmp_path / 'input'}')")
    exec(compile(source, "<nb>", "exec"), namespace)
    assert namespace["GRAPH_A_DIR"] == fake_input
    for source in cells[graphs_cell + 1:]:
        exec(compile(source, "<nb>", "exec"), namespace)
    figures = {p.name for p in (tmp_path / "fig").iterdir()}
    assert {"overview.csv", "calibration.png", "overlap_gnn_token.csv", "accuracy_by_size.csv",
            "top_confusion_pairs.csv", "family_confusion.csv", "family_matrix.png", "per_cwe_factors.csv",
            "per_cwe_correlations.csv", "accuracy_by_commit_size.csv"} <= figures
    frame = pd.read_csv(tmp_path / "out" / "test_samples.csv")
    assert len(frame) == 936 + 763 and (frame.n_seeds == 3).all()
    audit = pd.read_csv(tmp_path / "out" / "label_audit_with_predictions.csv")
    assert len(audit) == 50 and audit.n_correct.notna().all()
    assert (tmp_path / "submission.zip").is_file()
