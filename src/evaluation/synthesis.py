"""Task 5.1: gộp kết quả Task 4.1a đến 4.5 (và 5.3 nếu đã có) để trả lời RQ1 đến RQ4.

Mọi con số được đọc thẳng từ tệp kết quả đã commit trong repo, không chép tay. Mỗi phương
pháp được khai báo một lần trong ``METHODS`` cùng nguồn tệp và điều kiện lọc, nên bảng tổng
hợp không thể lệch khỏi tệp gốc.

Nguyên tắc đánh giá khách quan của task này:

- Macro-F1 trên cả 23 nhãn là metric chính, nhưng không bao giờ đứng một mình. Mỗi so sánh
  kèm weighted-F1, MCC, accuracy và macro recall (chính là balanced accuracy) để kiểm tra
  xem chênh lệch có cùng dấu trên các metric khác hay không.
- Hai nguồn bất định được báo riêng: độ lệch chuẩn qua ba seed và khoảng tin cậy bootstrap
  theo mẫu test (xem ``src.evaluation.statistics``).
- Một kết luận "khác biệt" phải vượt cả quy tắc độ lệch chuẩn của đồ án lẫn bootstrap.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

from .statistics import bootstrap_confusion, bootstrap_difference, scores_from_confusion, seed_rule, verdict

PROTOCOLS = ("project_wise", "seen_project")
REPORTED_METRICS = ("macro_f1", "weighted_f1", "mcc", "accuracy", "macro_recall", "macro_precision")
#: Metric phụ dùng để kiểm tra chiều của chênh lệch Macro-F1.
CHECK_METRICS = ("weighted_f1", "mcc", "accuracy", "macro_recall")
#: Ranh giới nhóm lớp theo tỷ lệ mẫu train cộng dồn, kiểu LIVABLE. 0,5 trùng ``head_fraction``
#: mặc định mà Task 4.3 dùng cho loss thích nghi, nên "nhóm đầu" mang cùng nghĩa ở hai task.
GROUP_CUTS = (0.5, 0.8)
GROUP_NAMES = ("đầu", "giữa", "đuôi")


@dataclass(frozen=True)
class Method:
    """Một phương pháp đã chạy, cùng nơi đọc kết quả của nó."""

    key: str
    label: str
    task: str
    family: str  # baseline, gnn hoặc text
    representation: str  # none, token, graph_a, graph_b, text
    results: str  # đường dẫn tương đối tới results.csv
    per_class: str
    confusion: str | None  # confusion_matrices.json, None nếu task gốc không lưu
    match: dict = field(default_factory=dict)  # lọc theo cột, ví dụ {"model": "gcn"}


def _graph_runs(key, label, task, directory, model, graph, results="results.csv",
                per_class="per_class.csv", confusion="confusion_matrices.json"):
    return Method(key, label, task, "gnn", graph, f"{directory}/{results}", f"{directory}/{per_class}",
                  f"{directory}/{confusion}", {"model": model, "graph": graph})


_A = "reports/graph/4_1a_results"
METHODS: tuple[Method, ...] = (
    *(Method(name, f"{name} (4.1a)", "4.1a", "baseline", representation,
             f"{_A}/baselines_results.csv", f"{_A}/baselines_per_class.csv", None, {"model": name})
      for name, representation in (("majority", "none"), ("random", "none"),
                                   ("token_method", "token"), ("token_nodes", "token"))),
    *(_graph_runs(f"{model}_{graph[-1]}_default", f"{model.upper()}-{graph[-1].upper()} mặc định (4.1a)",
                  "4.1a", _A, model, graph, "gnn_results.csv", "gnn_per_class.csv", "gnn_confusion_matrices.json")
      for model in ("gcn", "ggnn") for graph in ("graph_a", "graph_b")),
    _graph_runs("gcn_a_l1", "GCN-A tinh chỉnh L1 (4.1b)", "4.1b", "reports/graph/4_1b_results/final",
                "gcn", "graph_a"),
    _graph_runs("gcn_b_l1", "GCN-B L1 (4.1c)", "4.1c", "reports/graph/4_1c_results/L1", "gcn", "graph_b"),
    _graph_runs("ggnn_b_l1", "GGNN-B tinh chỉnh L1 (4.2)", "4.2", "reports/graph/4_2_results/final",
                "ggnn", "graph_b"),
    *(_graph_runs(f"arm_{arm.lower()}", label, "4.3", f"reports/graph/4_3_results/arms/{arm}", "ggnn", "graph_b")
      for arm, label in (("C0", "C0 đối chứng (4.3)"), ("P1", "P1 khởi tạo CodeBERT (4.3)"),
                         ("P2", "P2 loss thích nghi (4.3)"))),
    *(Method(key, label, "4.5", "text", "text", f"reports/graph/4_5_results/runs/{run}/results.csv",
             f"reports/graph/4_5_results/runs/{run}/per_class.csv",
             f"reports/graph/4_5_results/runs/{run}/confusion_matrices.json", {"model": "codebert"})
      for key, label, run in (("codebert_2", "CodeBERT 2 đoạn (4.5)", "codebert"),
                              ("codebert_4", "CodeBERT 4 đoạn (4.5)", "codebert_chunks4"))),
)

#: Nhánh của Task 5.3, chỉ được thêm khi thư mục kết quả đã có trong repo hoặc được chỉ định.
ABLATION_DIR = "reports/experiments/5_3_results/arms"

# Các phép so sánh được khai báo trước khi nhìn bảng tổng hợp, để không chọn cặp theo kết quả.
#: RQ1: mọi mô hình học được so với hai baseline token và baseline ngẫu nhiên.
RQ1_REFERENCES = ("token_nodes", "token_method", "random")
#: RQ2: cùng mô hình, cùng cấu hình, chỉ khác Graph B với Graph A. Dương nghĩa là Graph B hơn.
RQ2_PAIRS = (("gcn_b_default", "gcn_a_default"), ("ggnn_b_default", "ggnn_a_default"),
             ("gcn_b_l1", "gcn_a_l1"))
#: RQ2 phần ablation 5.3: F0 trừ từng nhánh. Dương nghĩa là loại cạnh bị bỏ có ích.
ABLATION_PAIRS = (("ablation_f0", "ablation_a1"), ("ablation_f0", "ablation_a2"),
                  ("ablation_f0", "ablation_a3"))


def ablation_methods(root: Path, directory: str | Path | None = None) -> list[Method]:
    """Các nhánh 5.3 có kết quả đầy đủ. Thiếu thì trả về rỗng để 5.1 vẫn chạy được."""
    from src.training.edge_ablation import ARM_LABELS, ARMS

    base = Path(directory) if directory else Path(root) / ABLATION_DIR
    found = []
    for arm in ARMS:
        if (base / arm / "results.csv").is_file():
            relative = base / arm
            found.append(_graph_runs(f"ablation_{arm.lower()}", f"{ARM_LABELS[arm]} (5.3)", "5.3",
                                     str(relative), "ggnn", "graph_b"))
    return found


def _read(root: Path, relative: str) -> pd.DataFrame:
    path = Path(relative) if Path(relative).is_absolute() else Path(root) / relative
    return pd.read_csv(path)


def _select(frame: pd.DataFrame, match: dict) -> pd.DataFrame:
    for column, value in match.items():
        frame = frame[frame[column] == value]
    return frame


def load_runs(root: Path, methods: Iterable[Method]) -> pd.DataFrame:
    """Một dòng cho mỗi (phương pháp, protocol, seed, split), kèm metric và chi phí."""
    frames = []
    for method in methods:
        frame = _select(_read(root, method.results), method.match).copy()
        if frame.empty:
            raise ValueError(f"Không có dòng nào cho {method.key} trong {method.results}")
        frame["method"] = method.key
        frames.append(frame)
    runs = pd.concat(frames, ignore_index=True)
    for column in ("n_params", "train_seconds", "peak_gpu_mb", "best_epoch", "epochs_run"):
        if column not in runs:
            runs[column] = np.nan
    keep = ["method", "protocol", "seed", "split", "n_eval", *REPORTED_METRICS,
            "n_params", "train_seconds", "peak_gpu_mb", "best_epoch", "epochs_run"]
    return runs[keep]


def load_per_class(root: Path, methods: Iterable[Method]) -> pd.DataFrame:
    frames = []
    for method in methods:
        frame = _select(_read(root, method.per_class), method.match).copy()
        frame["method"] = method.key
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)[
        ["method", "protocol", "seed", "split", "cwe", "precision", "recall", "f1", "support"]]


def _matching_key(keys: Iterable[str], protocol: str, seed: int | None, match: dict) -> str | None:
    """Tìm khóa confusion matrix của test, chịu được ba kiểu khóa của Task 4.1a, 4.x và 4.5."""
    wanted = {protocol, "test", *map(str, match.values())}
    if seed is not None:
        wanted.add(str(seed))
    hits = [k for k in keys if wanted <= set(k.split("|"))]
    if len(hits) > 1:
        raise ValueError(f"Nhiều confusion matrix khớp {sorted(wanted)}: {hits}")
    return hits[0] if hits else None


def load_confusions(root: Path, methods: Iterable[Method], overrides: dict[str, Path] | None = None,
                    seed: int = 42) -> dict[tuple[str, str], np.ndarray]:
    """Confusion matrix test của ``seed`` cho từng (phương pháp, protocol).

    Các task trước chỉ lưu confusion matrix của seed đầu tiên, nên bootstrap của 5.1 dựa trên
    seed 42. ``overrides`` trỏ một phương pháp sang tệp khác, dùng cho baseline của 4.1a vốn
    không commit confusion matrix và được chạy lại trong notebook 5.1.
    """
    overrides = overrides or {}
    out = {}
    for method in methods:
        source = overrides.get(method.key) or (Path(root) / method.confusion if method.confusion else None)
        if source is None or not Path(source).is_file():
            continue
        data = json.loads(Path(source).read_text(encoding="utf-8"))
        for protocol in PROTOCOLS:
            # Baseline token và majority không phụ thuộc seed, khóa của chúng không có seed.
            key = _matching_key(data, protocol, seed, method.match) or _matching_key(data, protocol, None,
                                                                                    method.match)
            if key is not None:
                out[(method.key, protocol)] = np.asarray(data[key], dtype=np.int64)
    return out


def check_confusions(runs: pd.DataFrame, confusions: dict, seed: int = 42, tol: float = 1e-9) -> pd.DataFrame:
    """Tính lại metric từ confusion matrix và đối chiếu với ``results.csv`` của cùng seed.

    Một dòng lệch tức là confusion matrix không thuộc lần chạy đó, nên bootstrap sẽ sai.
    """
    rows = []
    for (method, protocol), cm in confusions.items():
        recorded = runs[(runs.method == method) & (runs.protocol == protocol) & (runs.split == "test")]
        recorded = recorded[recorded.seed == seed] if (recorded.seed == seed).any() else recorded.head(1)
        scores = scores_from_confusion(cm)
        worst = max(abs(scores[m] - float(recorded.iloc[0][m])) for m in REPORTED_METRICS)
        rows.append({"method": method, "protocol": protocol, "n": int(cm.sum()),
                     "max_abs_diff": worst, "ok": worst <= tol})
    return pd.DataFrame(rows)


#: Baseline không có phép tính dấu phẩy động nhạy với phần cứng: chạy lại ở đâu cũng phải trùng tuyệt đối.
DETERMINISTIC_BASELINES = ("majority", "random")
BASELINE_TOLERANCE = 0.01


def baseline_reproduction(committed: pd.DataFrame, rerun: pd.DataFrame,
                          tolerance: float = BASELINE_TOLERANCE) -> pd.DataFrame:
    """So baseline 4.1a chạy lại với kết quả đã commit; trả về độ lệch lớn nhất theo mô hình và split.

    ``majority`` và ``random`` phải trùng tuyệt đối. Hai baseline token fit hồi quy logistic bằng
    lbfgs, mà kết quả đổi ở chữ số thập phân thứ ba khi đổi loại CPU: cùng mã, cùng dữ liệu, máy CPU
    của Kaggle trùng tuyệt đối còn máy GPU lệch 0,0028. Với chúng chỉ đòi lệch dưới ``tolerance``,
    nhỏ hơn nhiều so với nửa độ rộng CI bootstrap của Macro-F1 (khoảng 0,017 trên ``project_wise``).
    """
    keys = ["protocol", "split", "model", "seed"]
    merged = committed.merge(rerun, on=keys, suffixes=("_old", "_new"), how="outer", indicator=True)
    if (merged["_merge"] != "both").any():
        raise ValueError("Baseline chạy lại thiếu hoặc thừa dòng so với kết quả đã commit")
    merged["max_abs_diff"] = pd.concat([(merged[f"{m}_old"] - merged[f"{m}_new"]).abs()
                                        for m in REPORTED_METRICS], axis=1).max(axis=1)
    table = merged.groupby(["model", "protocol", "split"], as_index=False).max_abs_diff.max()
    exact = table.model.isin(DETERMINISTIC_BASELINES)
    if (table.loc[exact, "max_abs_diff"] > 0).any():
        raise ValueError("majority hoặc random không trùng tuyệt đối:\n" + table[exact].to_string())
    if (table.max_abs_diff > tolerance).any():
        raise ValueError(f"Baseline token lệch quá {tolerance}:\n" + table.to_string())
    return table


def summarize(runs: pd.DataFrame, split: str = "test") -> pd.DataFrame:
    """Trung bình và độ lệch chuẩn tổng thể (ddof = 0, quy ước của đồ án) theo seed."""
    sub = runs[runs.split == split]
    grouped = sub.groupby(["method", "protocol"], sort=False)
    table = grouped[list(REPORTED_METRICS)].agg(["mean", lambda s: s.std(ddof=0)])
    table.columns = [f"{metric}_{'mean' if stat == 'mean' else 'std'}" for metric, stat in table.columns]
    table["n_seeds"] = grouped.size()
    for column in ("n_params", "train_seconds", "peak_gpu_mb"):
        table[column] = grouped[column].mean()
    return table.reset_index()


def bootstrap_table(confusions: dict, n_boot: int = 2000, seed: int = 0) -> pd.DataFrame:
    rows = []
    for (method, protocol), cm in confusions.items():
        result = bootstrap_confusion(cm, n_boot, seed)
        row = {"method": method, "protocol": protocol}
        for metric in REPORTED_METRICS:
            row.update({f"{metric}_point": result[metric]["point"], f"{metric}_low": result[metric]["low"],
                        f"{metric}_high": result[metric]["high"]})
        row["n_predicted_classes"] = int((cm.sum(axis=0) > 0).sum())
        rows.append(row)
    return pd.DataFrame(rows)


def compare(summary: pd.DataFrame, confusions: dict, pairs: Iterable[tuple[str, str]],
            protocols: Iterable[str] = PROTOCOLS, n_boot: int = 2000, seed: int = 0) -> pd.DataFrame:
    """So sánh từng cặp (A, B) bằng ba nguồn bằng chứng, xem ``statistics.verdict``."""
    indexed = summary.set_index(["method", "protocol"])
    rows = []
    for a, b in pairs:
        for protocol in protocols:
            if (a, protocol) not in indexed.index or (b, protocol) not in indexed.index:
                continue
            ra, rb = indexed.loc[(a, protocol)], indexed.loc[(b, protocol)]
            delta = ra["macro_f1_mean"] - rb["macro_f1_mean"]
            rule = seed_rule(ra["macro_f1_mean"], ra["macro_f1_std"], rb["macro_f1_mean"], rb["macro_f1_std"])
            row = {"A": a, "B": b, "protocol": protocol, "macro_f1_A": ra["macro_f1_mean"],
                   "macro_f1_B": rb["macro_f1_mean"], "delta": delta,
                   "max_std": max(ra["macro_f1_std"], rb["macro_f1_std"]), "seed_rule": rule}
            for metric in CHECK_METRICS:
                row[f"delta_{metric}"] = ra[f"{metric}_mean"] - rb[f"{metric}_mean"]
            agree = sum(np.sign(row[f"delta_{m}"]) == np.sign(delta) for m in CHECK_METRICS) if delta else 0
            row["metrics_same_sign"] = f"{agree}/{len(CHECK_METRICS)}"
            low = high = None
            if (a, protocol) in confusions and (b, protocol) in confusions:
                diff = bootstrap_difference(confusions[(a, protocol)], confusions[(b, protocol)], n_boot, seed)
                low, high = diff["low"], diff["high"]
            row.update({"boot_low": low, "boot_high": high,
                        "verdict": verdict(rule, low, high, agree, len(CHECK_METRICS))})
            rows.append(row)
    return pd.DataFrame(rows)


def prediction_matrix(predictions: pd.DataFrame, protocol: str, split: str = "test",
                      order: Iterable[str] | None = None) -> tuple[list[str], np.ndarray, np.ndarray]:
    """Xếp prediction của một nhánh thành mảng ``[seed, mẫu]`` theo thứ tự ``sample_id`` cố định.

    Trả về (danh sách sample_id, nhãn thật, prediction). Báo lỗi nếu các seed không phủ cùng
    một tập mẫu, vì khi đó so sánh ghép cặp không còn hợp lệ.
    """
    sub = predictions[(predictions.protocol == protocol) & (predictions.split == split)]
    table = sub.pivot(index="sample_id", columns="seed", values="y_pred")
    if table.isna().any().any():
        raise ValueError(f"Các seed không phủ cùng tập mẫu ({protocol}, {split})")
    ids = list(order) if order is not None else sorted(table.index)
    if set(ids) != set(table.index):
        raise ValueError("Tập mẫu khác với thứ tự yêu cầu")
    truth = sub.drop_duplicates("sample_id").set_index("sample_id").y_true
    return ids, truth.loc[ids].to_numpy(), table.loc[ids].to_numpy().T


def paired_comparison(predictions: dict[str, pd.DataFrame], control: str, n_classes: int,
                      protocols: Iterable[str] = PROTOCOLS, n_boot: int = 2000, seed: int = 0) -> pd.DataFrame:
    """So từng nhánh với nhánh đối chứng bằng bootstrap ghép cặp gộp ba seed, trên mọi metric chính.

    Dùng khi các nhánh lưu prediction từng mẫu trên cùng tập test, như Task 5.3. ``delta`` là
    nhánh đối chứng trừ nhánh được so, nên dương nghĩa là thay đổi của nhánh làm giảm điểm.
    """
    from .statistics import bootstrap_paired_difference

    rows = []
    for protocol in protocols:
        ids, truth, base = prediction_matrix(predictions[control], protocol)
        for arm, frame in predictions.items():
            if arm == control:
                continue
            _, other_truth, preds = prediction_matrix(frame, protocol, order=ids)
            if not np.array_equal(truth, other_truth):
                raise ValueError(f"Nhãn thật của {arm} khác nhánh đối chứng")
            for metric in REPORTED_METRICS:
                diff = bootstrap_paired_difference(truth, base, preds, n_classes, n_boot, seed, metric=metric)
                rows.append({"arm": arm, "protocol": protocol, "metric": metric, **diff,
                             "excludes_zero": diff["low"] > 0 or diff["high"] < 0})
    return pd.DataFrame(rows)


def valid_samples(manifest: Path, failed: Path) -> pd.DataFrame:
    """7.799 mẫu hợp lệ: manifest của Task 2.3 trừ các mẫu Task 3.3 không trích được graph."""
    rows = pd.read_csv(manifest)
    excluded = set(pd.read_csv(failed).sample_id)
    return rows[~rows.sample_id.isin(excluded)].reset_index(drop=True)


def cumulative_groups(counts: dict[str, int], cuts: tuple[float, ...] = GROUP_CUTS,
                      names: tuple[str, ...] = GROUP_NAMES) -> dict[str, str]:
    """Gán nhóm theo tỷ lệ mẫu train cộng dồn, lớp nhiều mẫu trước.

    Một lớp vào nhóm hiện tại khi phần cộng dồn **trước** nó còn dưới ngưỡng, giống hệt
    ``losses.head_class_mask``. Lớp vắng mặt trong train luôn ở nhóm cuối.
    """
    if len(names) != len(cuts) + 1 or list(cuts) != sorted(cuts) or not all(0 < c < 1 for c in cuts):
        raise ValueError("Ngưỡng phải tăng dần trong (0, 1) và có đúng len(cuts) + 1 tên nhóm")
    total = sum(counts.values())
    groups, cumulative, level = {}, 0, 0
    for cwe, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        while level < len(cuts) and cumulative >= cuts[level] * total:
            level += 1
        groups[cwe] = names[level] if count > 0 else names[-1]
        cumulative += count
    return groups


def class_groups(samples: pd.DataFrame, labels: Iterable[str]) -> dict[str, dict[str, str]]:
    """Nhóm đầu, giữa, đuôi của từng protocol, tính **chỉ từ train** nên không rò rỉ test."""
    out = {}
    for protocol in PROTOCOLS:
        train = samples[samples[f"{protocol}_split"] == "train"].cwe.value_counts()
        out[protocol] = cumulative_groups({cwe: int(train.get(cwe, 0)) for cwe in labels})
    return out


def group_scores(per_class: pd.DataFrame, groups: dict[str, dict[str, str]], split: str = "test") -> pd.DataFrame:
    """F1 trung bình và accuracy gộp của từng nhóm lớp, theo seed rồi lấy trung bình ± độ lệch chuẩn.

    Accuracy của nhóm là tổng số mẫu đoán đúng chia tổng số mẫu của nhóm, đúng cách LIVABLE báo.
    """
    sub = per_class[per_class.split == split].copy()
    sub["group"] = [groups[p][c] for p, c in zip(sub.protocol, sub.cwe)]
    sub["correct"] = sub.recall * sub.support
    per_seed = sub.groupby(["method", "protocol", "group", "seed"]).agg(
        f1=("f1", "mean"), correct=("correct", "sum"), support=("support", "sum"),
        n_cwe=("cwe", "size"), zero_f1=("f1", lambda s: int((s == 0).sum())))
    per_seed["accuracy"] = per_seed.correct / per_seed.support.where(per_seed.support > 0)
    stats = per_seed.groupby(["method", "protocol", "group"]).agg(
        f1_mean=("f1", "mean"), f1_std=("f1", lambda s: s.std(ddof=0)),
        accuracy_mean=("accuracy", "mean"), accuracy_std=("accuracy", lambda s: s.std(ddof=0)),
        n_cwe=("n_cwe", "first"), support=("support", "first"), zero_f1_mean=("zero_f1", "mean"))
    return stats.reset_index()


def per_cwe_table(per_class: pd.DataFrame, methods: Iterable[str], protocol: str = "project_wise",
                  split: str = "test") -> pd.DataFrame:
    """F1 theo CWE, trung bình ba seed, một cột cho mỗi phương pháp."""
    sub = per_class[(per_class.split == split) & (per_class.protocol == protocol)
                    & per_class.method.isin(list(methods))]
    table = sub.groupby(["cwe", "method"]).f1.mean().unstack("method")[list(methods)]
    table.insert(0, "support", sub.groupby("cwe").support.first())
    return table.sort_values("support", ascending=False)


def protocol_gap(summary: pd.DataFrame, confusions: dict, n_boot: int = 2000, seed: int = 0) -> pd.DataFrame:
    """RQ3: seen_project trừ project_wise cho từng phương pháp, kèm bootstrap độc lập.

    Hai protocol có hai tập test khác nhau, nên rút độc lập là đúng thiết kế chứ không chỉ là
    cách thận trọng như khi so hai mô hình trên cùng tập test.
    """
    pivot = summary.set_index(["method", "protocol"])
    rows = []
    for method in summary.method.unique():
        if (method, "project_wise") not in pivot.index or (method, "seen_project") not in pivot.index:
            continue
        pw, sp = pivot.loc[(method, "project_wise")], pivot.loc[(method, "seen_project")]
        row = {"method": method, "project_wise": pw.macro_f1_mean, "seen_project": sp.macro_f1_mean,
               "gap": sp.macro_f1_mean - pw.macro_f1_mean,
               "ratio": sp.macro_f1_mean / pw.macro_f1_mean if pw.macro_f1_mean else np.nan,
               "seed_rule": seed_rule(sp.macro_f1_mean, sp.macro_f1_std, pw.macro_f1_mean, pw.macro_f1_std),
               "gap_mcc": sp.mcc_mean - pw.mcc_mean, "gap_weighted_f1": sp.weighted_f1_mean - pw.weighted_f1_mean}
        if (method, "seen_project") in confusions and (method, "project_wise") in confusions:
            diff = bootstrap_difference(confusions[(method, "seen_project")], confusions[(method, "project_wise")],
                                        n_boot, seed)
            row.update({"boot_low": diff["low"], "boot_high": diff["high"]})
        rows.append(row)
    return pd.DataFrame(rows)


def rank_agreement(summary: pd.DataFrame, protocol: str) -> pd.DataFrame:
    """Tương quan hạng Spearman giữa xếp hạng theo Macro-F1 và theo từng metric khác.

    Nếu tương quan thấp, thứ hạng theo Macro-F1 không được các metric khác xác nhận, nên
    không được báo một phương pháp là "tốt nhất" chỉ dựa trên Macro-F1.
    """
    sub = summary[summary.protocol == protocol].set_index("method")
    return pd.DataFrame([{"metric": metric,
                          "spearman_vs_macro_f1": sub["macro_f1_mean"].rank().corr(sub[f"{metric}_mean"].rank())}
                         for metric in REPORTED_METRICS if metric != "macro_f1"])


def validation_test_agreement(runs: pd.DataFrame, protocol: str) -> dict[str, float]:
    """Spearman giữa Macro-F1 validation và test qua các phương pháp có cả hai."""
    sub = runs[runs.protocol == protocol].groupby(["method", "split"]).macro_f1.mean().unstack("split")
    sub = sub.dropna(subset=["validation", "test"])
    return {"n_methods": len(sub), "spearman": sub.validation.rank().corr(sub.test.rank())}


def extraction_cost(samples_all: Path, failed: Path) -> pd.DataFrame:
    """Tỷ lệ mẫu không trích được graph theo CWE, đọc từ danh sách mẫu lỗi của Task 3.3.

    Graph A và Graph B được trích trong cùng một lượt Joern, nên tỷ lệ lỗi là chung cho hai graph.
    """
    manifest = pd.read_csv(samples_all)
    failed_rows = pd.read_csv(failed)
    total = manifest.cwe.value_counts()
    lost = failed_rows.cwe.value_counts().reindex(total.index, fill_value=0)
    return (pd.DataFrame({"total": total, "failed": lost, "failed_rate": lost / total})
            .sort_values("failed_rate", ascending=False).rename_axis("cwe").reset_index())


def labels_from_schema(schema: Path) -> list[str]:
    import yaml

    mapping = yaml.safe_load(Path(schema).read_text(encoding="utf-8"))["cwe_mapping"]
    return [cwe for cwe, _ in sorted(mapping.items(), key=lambda kv: kv[1])]

