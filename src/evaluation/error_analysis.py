"""Task 5.2: phân tích lỗi dựa trên prediction đã lưu.

Module này chỉ dùng để giải thích lỗi: không điều chỉnh lại nhãn, không xóa dòng. Mỗi phân tích
đặt kết quả quan sát cạnh một mức kỳ vọng hoặc một khoảng tin cậy, để tránh đọc một con số cao
hay thấp thành kết luận khi nó chỉ là hệ quả của phân bố lớp:

- Nhầm trong cùng họ CWE được so với tỷ lệ kỳ vọng nếu dự đoán độc lập với nhãn thật.
- Accuracy theo kích thước graph được báo cùng số mẫu của từng nhóm.
- Tỷ lệ nhiễu nhãn từ mẫu kiểm tra thủ công được báo cùng khoảng tin cậy Wilson.
"""

from __future__ import annotations

from typing import Any, Iterable, Sequence

import numpy as np
import pandas as pd

from .statistics import wilson_interval

#: Họ CWE do nhóm tự gom theo các nhóm của CWE-699 (Software Development View), để xem mô hình nhầm
#: trong cùng một họ lỗi hay nhầm lung tung. Đây là cách gom để phân tích, không phải phân cấp
#: chính thức của MITRE: CWE-189, CWE-264 và CWE-399 vốn là category cũ chứ không phải weakness.
CWE_FAMILIES = {
    "bộ đệm": ("CWE-119", "CWE-120", "CWE-125", "CWE-787"),
    "con trỏ và vòng đời bộ nhớ": ("CWE-415", "CWE-416", "CWE-476", "CWE-401"),
    "số học": ("CWE-189", "CWE-190", "CWE-369"),
    "tài nguyên và từ chối dịch vụ": ("CWE-399", "CWE-400", "CWE-770", "CWE-835"),
    "kiểm tra đầu vào và điều kiện lỗi": ("CWE-20", "CWE-617", "CWE-703"),
    "quyền và lộ thông tin": ("CWE-200", "CWE-264", "CWE-295"),
    "đường dẫn tệp": ("CWE-22", "CWE-59"),
}
#: Gom thô hơn: an toàn bộ nhớ (hai họ đầu) so với phần còn lại, theo gợi ý "lỗi bộ nhớ" của plan.
MEMORY_FAMILIES = ("bộ đệm", "con trỏ và vòng đời bộ nhớ")
COARSE_FAMILIES = {
    "bộ nhớ": tuple(c for name in MEMORY_FAMILIES for c in CWE_FAMILIES[name]),
    "khác": tuple(c for name, items in CWE_FAMILIES.items() if name not in MEMORY_FAMILIES for c in items),
}

#: Thang phân loại của bài DiverseVul khi kiểm tra thủ công 50 mẫu, giữ nguyên để so được với họ.
AUDIT_VERDICTS = {
    "correct": "Hàm thực sự chứa lỗ hổng",
    "spread": "Lỗ hổng trải trên nhiều hàm, hàm này chỉ là một phần",
    "consistency": "Hàm chỉ được sửa cho nhất quán với bản vá, bản thân không có lỗ hổng",
    "irrelevant": "Thay đổi không liên quan tới lỗ hổng",
    "unsure": "Không đủ thông tin để kết luận",
}
AUDIT_CWE = {"yes": "CWE của nhãn khớp lỗ hổng", "no": "Hàm có lỗ hổng nhưng CWE khác",
             "unsure": "Không đủ thông tin", "na": "Không áp dụng vì hàm không có lỗ hổng"}


def family_of(cwe: str) -> str:
    for family, members in CWE_FAMILIES.items():
        if cwe in members:
            return family
    raise KeyError(f"CWE chưa được gom họ: {cwe}")


def confusion_pairs(cm: Sequence[Sequence[int]] | np.ndarray, labels: Sequence[str],
                    top_k: int = 10) -> pd.DataFrame:
    """Các cặp (thật, dự đoán) ngoài đường chéo bị nhầm nhiều nhất."""
    cm = np.asarray(cm, dtype=np.int64)
    errors = cm.sum() - np.trace(cm)
    rows = [{"true": labels[i], "pred": labels[j], "count": int(cm[i, j]),
             "share_of_errors": cm[i, j] / errors if errors else 0.0,
             "share_of_true_class": cm[i, j] / cm[i].sum() if cm[i].sum() else 0.0,
             "same_family": family_of(labels[i]) == family_of(labels[j])}
            for i in range(len(labels)) for j in range(len(labels)) if i != j and cm[i, j]]
    frame = pd.DataFrame(rows)
    return frame.sort_values("count", ascending=False).head(top_k).reset_index(drop=True) if rows else frame


def family_confusion(cm: Sequence[Sequence[int]] | np.ndarray, labels: Sequence[str],
                     families: dict[str, Sequence[str]] | None = None) -> dict[str, float]:
    """Tỷ lệ lỗi rơi vào cùng họ CWE, so với tỷ lệ kỳ vọng khi dự đoán độc lập với nhãn thật.

    Kỳ vọng được tính chỉ trên các ô ngoài đường chéo: mỗi ô (i, j) được trọng số bằng
    ``số mẫu thật của i × số lần dự đoán j``. Nhờ vậy một mô hình hay đoán lớp lớn như CWE-787
    không được tính là "nhầm có cấu trúc" chỉ vì lớp đó nằm trong họ bộ đệm đông thành viên.
    ``lift`` lớn hơn 1 nghĩa là lỗi tập trung trong họ nhiều hơn mức ngẫu nhiên.
    """
    families = families or CWE_FAMILIES
    member = {cwe: name for name, items in families.items() for cwe in items}
    cm = np.asarray(cm, dtype=float)
    same = np.array([[member[a] == member[b] for b in labels] for a in labels])
    off = ~np.eye(len(labels), dtype=bool)
    errors = cm[off].sum()
    expected_weights = np.outer(cm.sum(1), cm.sum(0))[off]
    observed = cm[off & same].sum() / errors if errors else float("nan")
    expected = (expected_weights * same[off]).sum() / expected_weights.sum() if expected_weights.sum() else float("nan")
    return {"n_errors": int(errors), "within_family_errors": int(cm[off & same].sum()),
            "observed_share": float(observed), "expected_share": float(expected),
            "lift": float(observed / expected) if expected else float("nan")}


def family_matrix(cm: Sequence[Sequence[int]] | np.ndarray, labels: Sequence[str]) -> pd.DataFrame:
    """Gộp confusion matrix CWE thành ma trận họ × họ (hàng = thật, cột = dự đoán)."""
    names = list(CWE_FAMILIES)
    index = {cwe: names.index(family_of(cwe)) for cwe in labels}
    out = np.zeros((len(names), len(names)), dtype=np.int64)
    cm = np.asarray(cm, dtype=np.int64)
    for i, a in enumerate(labels):
        for j, b in enumerate(labels):
            out[index[a], index[b]] += cm[i, j]
    return pd.DataFrame(out, index=names, columns=names)


def graph_profile(items: Iterable[dict[str, Any]]) -> pd.DataFrame:
    """Kích thước và thành phần cạnh của từng graph trong một tệp ``.pt`` của Task 4.0."""
    rows = []
    for item in items:
        edge_type = item["edge_type"]
        counts = [int((edge_type == t).sum()) for t in (0, 1, 2)]
        rows.append({"sample_id": item["sample_id"], "n_nodes": int(item["x_type"].shape[0]),
                     "n_ast": counts[0], "n_cfg": counts[1], "n_data_dep": counts[2],
                     "n_edges": int(edge_type.shape[0]), "oversized": bool(item["is_oversized"])})
    return pd.DataFrame(rows)


def binned_accuracy(frame: pd.DataFrame, column: str, bins: int = 5) -> pd.DataFrame:
    """Accuracy, xác suất trung bình cho nhãn thật và số mẫu theo nhóm phân vị của ``column``.

    Cần cột ``correct`` (bool) và ``p_true``. Nhóm theo phân vị để mỗi nhóm có số mẫu gần bằng
    nhau, tránh nhóm đuôi chỉ vài mẫu mà accuracy dao động mạnh.
    """
    binned = pd.qcut(frame[column], q=bins, duplicates="drop")
    out = frame.groupby(binned, observed=True).agg(
        n=("correct", "size"), accuracy=("correct", "mean"), mean_p_true=("p_true", "mean"),
        low=(column, "min"), high=(column, "max"))
    out.index = out.index.astype(str)
    return out.reset_index(names=f"{column}_bin")


def seed_agreement(predictions: pd.DataFrame) -> pd.DataFrame:
    """Mỗi mẫu bị đoán sai bởi bao nhiêu seed; ``n_correct`` từ 0 tới số seed.

    Mẫu sai ở mọi seed là lỗi ổn định, đáng xem hơn mẫu chỉ sai ở một seed vốn có thể do nhiễu
    của huấn luyện.
    """
    frame = predictions.assign(correct=predictions.y_true == predictions.y_pred)
    return frame.groupby(["protocol", "sample_id"]).agg(
        y_true=("y_true", "first"), n_seeds=("seed", "nunique"), n_correct=("correct", "sum"),
        n_distinct_pred=("y_pred", "nunique"), mean_p_true=("p_true", "mean")).reset_index()


def calibration(confidence: Sequence[float], correct: Sequence[bool], n_bins: int = 10) -> tuple[float, pd.DataFrame]:
    """Expected Calibration Error và bảng độ tin cậy theo khoảng xác suất đều nhau.

    ECE cao nghĩa là xác suất của mô hình không dùng được làm độ tin cậy cho người dùng demo.
    """
    confidence = np.asarray(confidence, dtype=float)
    correct = np.asarray(correct, dtype=float)
    edges = np.linspace(0, 1, n_bins + 1)
    which = np.clip(np.digitize(confidence, edges[1:-1]), 0, n_bins - 1)
    rows, ece = [], 0.0
    for b in range(n_bins):
        mask = which == b
        if not mask.any():
            continue
        gap = abs(correct[mask].mean() - confidence[mask].mean())
        ece += mask.mean() * gap
        rows.append({"bin": f"{edges[b]:.1f}-{edges[b + 1]:.1f}", "n": int(mask.sum()),
                     "confidence": float(confidence[mask].mean()), "accuracy": float(correct[mask].mean())})
    return float(ece), pd.DataFrame(rows)


def top_k_accuracy(rank_true: Sequence[int], k: int) -> float:
    return float(np.mean(np.asarray(rank_true) <= k))


def project_concentration(samples: pd.DataFrame, protocol: str) -> pd.DataFrame:
    """Với mỗi CWE trong train: số project và tỷ phần của project đóng góp nhiều nhất."""
    train = samples[samples[f"{protocol}_split"] == "train"]
    grouped = train.groupby("cwe").project
    return pd.DataFrame({"train_n": grouped.size(), "n_projects": grouped.nunique(),
                         "top_project": grouped.agg(lambda s: s.value_counts().index[0]),
                         "top_project_share": grouped.agg(lambda s: s.value_counts(normalize=True).iloc[0])}
                        ).reset_index()


def functions_per_commit(samples: pd.DataFrame) -> pd.Series:
    """Số hàm hợp lệ của cùng commit, đo trên toàn bộ 7.799 mẫu không phân biệt split.

    Commit sửa nhiều hàm là dấu hiệu nhãn yếu: DiverseVul gán nhãn mọi hàm bị sửa trong commit
    vá lỗi, trong khi lỗ hổng thường chỉ nằm ở một vài hàm.
    """
    return samples.groupby("commit").sample_id.transform("size").set_axis(samples.sample_id)


def select_audit_sample(samples: pd.DataFrame, protocol: str = "project_wise", split: str = "test",
                        n: int = 50, seed: int = 42) -> pd.DataFrame:
    """Rút ngẫu nhiên đơn giản ``n`` mẫu để kiểm tra nhãn thủ công.

    Việc chọn **không** dùng prediction của mô hình, nên tỷ lệ nhiễu ước lượng được là ước lượng
    không chệch cho tập test, và có thể đối chiếu sau với việc mô hình đúng hay sai.
    """
    pool = samples[samples[f"{protocol}_split"] == split]
    if len(pool) < n:
        raise ValueError(f"Chỉ có {len(pool)} mẫu, cần {n}")
    return pool.sample(n=n, random_state=seed).sort_values("sample_id", key=lambda s: s.str[4:].astype(int))


def summarize_audit(sheet: pd.DataFrame) -> pd.DataFrame:
    """Tỷ lệ của từng kết luận trong bảng kiểm tra thủ công, kèm khoảng tin cậy Wilson 95%.

    Chỉ tính các dòng đã điền ``verdict``. Bảng có thêm dòng "nhãn dùng được", tức hàm có lỗ hổng
    **và** CWE khớp, là đại lượng quyết định trần của bài toán phân loại CWE.
    """
    done = sheet[sheet.verdict.fillna("").str.strip() != ""].copy()
    unknown = set(done.verdict) - set(AUDIT_VERDICTS)
    if unknown:
        raise ValueError(f"Giá trị verdict không hợp lệ: {sorted(unknown)}")
    n = len(done)
    if n == 0:
        return pd.DataFrame(columns=["kết luận", "n", "tỷ lệ", "wilson_low", "wilson_high"])
    rows = []
    for key, text in AUDIT_VERDICTS.items():
        k = int((done.verdict == key).sum())
        rows.append({"kết luận": text, "n": k, "tỷ lệ": k / n, **dict(zip(("wilson_low", "wilson_high"),
                                                                       wilson_interval(k, n)))})
    usable = int(((done.verdict == "correct") & (done.cwe_match.fillna("").str.strip() == "yes")).sum())
    rows.append({"kết luận": "Nhãn dùng được: có lỗ hổng và đúng CWE", "n": usable, "tỷ lệ": usable / n,
                 **dict(zip(("wilson_low", "wilson_high"), wilson_interval(usable, n)))})
    return pd.DataFrame(rows)
