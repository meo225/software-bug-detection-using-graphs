"""Thống kê dùng chung cho Phase 5: metric từ confusion matrix, bootstrap và khoảng tin cậy.

Mọi metric chính của đồ án (Macro-F1, weighted-F1, accuracy, MCC, macro precision và recall)
chỉ phụ thuộc vào confusion matrix. Vì vậy bootstrap theo mẫu test, tức rút lại các mẫu test có
hoàn lại, tương đương đúng với rút đa thức trên các ô của confusion matrix. Nhờ đó Task 5.1 tính
được khoảng tin cậy cho mọi lần chạy đã lưu confusion matrix mà không cần prediction từng mẫu.

Hai nguồn bất định được báo riêng, không gộp:

- Theo seed: độ lệch chuẩn qua ba seed, đo độ nhạy của huấn luyện.
- Theo mẫu test: khoảng tin cậy bootstrap, đo độ nhạy của việc tập test chỉ có vài trăm mẫu.
"""

from __future__ import annotations

import math
from typing import Sequence

import numpy as np

SCALAR_METRICS = ("macro_f1", "weighted_f1", "accuracy", "mcc", "macro_precision", "macro_recall")


def _per_class(cm: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    tp = np.diagonal(cm, axis1=-2, axis2=-1).astype(float)
    predicted = cm.sum(axis=-2).astype(float)  # tổng cột: số lần dự đoán lớp đó
    support = cm.sum(axis=-1).astype(float)  # tổng hàng: số mẫu thật của lớp đó
    with np.errstate(divide="ignore", invalid="ignore"):
        precision = np.where(predicted > 0, tp / predicted, 0.0)
        recall = np.where(support > 0, tp / support, 0.0)
        f1 = np.where(predicted + support > 0, 2 * tp / (predicted + support), 0.0)
    return precision, recall, f1, support


def scores_from_confusion(cm: Sequence[Sequence[int]] | np.ndarray) -> dict[str, np.ndarray | float]:
    """Metric vô hướng từ một hoặc nhiều confusion matrix (hàng = thật, cột = dự đoán).

    Nhận mảng ``[K, K]`` hoặc ``[B, K, K]``. Quy ước khớp ``classification_report``: lớp không
    có mẫu thật vẫn được tính vào Macro-F1 với điểm 0, và ``zero_division`` bằng 0.
    """
    cm = np.asarray(cm, dtype=float)
    single = cm.ndim == 2
    if single:
        cm = cm[None]
    precision, recall, f1, support = _per_class(cm)
    n = cm.sum(axis=(-2, -1))
    trace = np.diagonal(cm, axis1=-2, axis2=-1).sum(-1)
    predicted = cm.sum(axis=-2)
    with np.errstate(divide="ignore", invalid="ignore"):
        accuracy = np.where(n > 0, trace / n, 0.0)
        weighted = np.where(n > 0, (f1 * support).sum(-1) / n, 0.0)
        # MCC đa lớp của Gorodkin (2004), cùng công thức sklearn dùng.
        cov_ytyp = trace * n - (predicted * support).sum(-1)
        cov_ypyp = n ** 2 - (predicted ** 2).sum(-1)
        cov_ytyt = n ** 2 - (support ** 2).sum(-1)
        denominator = np.sqrt(cov_ypyp * cov_ytyt)
        mcc = np.where(denominator > 0, cov_ytyp / denominator, 0.0)
    out = {"macro_f1": f1.mean(-1), "weighted_f1": weighted, "accuracy": accuracy, "mcc": mcc,
           "macro_precision": precision.mean(-1), "macro_recall": recall.mean(-1)}
    return {k: float(v[0]) for k, v in out.items()} if single else out


def resample_confusion(cm: Sequence[Sequence[int]] | np.ndarray, n_boot: int,
                       rng: np.random.Generator) -> np.ndarray:
    """``n_boot`` confusion matrix bootstrap, mỗi bản rút lại đúng số mẫu test có hoàn lại."""
    cm = np.asarray(cm, dtype=np.int64)
    n = int(cm.sum())
    if n == 0:
        raise ValueError("Confusion matrix rỗng")
    flat = cm.ravel() / n
    return rng.multinomial(n, flat, size=n_boot).reshape(n_boot, *cm.shape)


def bootstrap_confusion(cm: Sequence[Sequence[int]] | np.ndarray, n_boot: int = 2000,
                        seed: int = 0, level: float = 0.95) -> dict[str, dict[str, float]]:
    """Ước lượng điểm và khoảng tin cậy bách phân vị cho mọi metric trong ``SCALAR_METRICS``."""
    rng = np.random.default_rng(seed)
    point = scores_from_confusion(cm)
    samples = scores_from_confusion(resample_confusion(cm, n_boot, rng))
    alpha = (1 - level) / 2
    return {m: {"point": point[m], "low": float(np.quantile(samples[m], alpha)),
                "high": float(np.quantile(samples[m], 1 - alpha))} for m in SCALAR_METRICS}


def bootstrap_difference(cm_a, cm_b, n_boot: int = 2000, seed: int = 0, level: float = 0.95,
                         metric: str = "macro_f1") -> dict[str, float]:
    """Khoảng tin cậy của ``metric(A) - metric(B)`` khi hai bên được rút **độc lập**.

    Dùng khi chỉ có confusion matrix, không có prediction từng mẫu để ghép cặp. Hai mô hình
    chấm trên cùng tập test thường tương quan dương, nên rút độc lập cho khoảng rộng hơn
    bootstrap ghép cặp, tức là thận trọng: khoảng không chứa 0 thì khác biệt càng đáng tin.
    """
    rng = np.random.default_rng(seed)
    a = scores_from_confusion(resample_confusion(cm_a, n_boot, rng))[metric]
    b = scores_from_confusion(resample_confusion(cm_b, n_boot, rng))[metric]
    return _difference_summary(scores_from_confusion(cm_a)[metric] - scores_from_confusion(cm_b)[metric],
                               a - b, level)


def bootstrap_paired_difference(y_true: Sequence[int], pred_a: Sequence[int], pred_b: Sequence[int],
                                n_classes: int, n_boot: int = 2000, seed: int = 0, level: float = 0.95,
                                metric: str = "macro_f1") -> dict[str, float]:
    """Bootstrap **ghép cặp**: cùng một bộ chỉ số mẫu test cho cả hai mô hình mỗi lần rút.

    Cần prediction từng mẫu theo cùng thứ tự. Đây là cách so sánh chặt nhất hai mô hình trên
    cùng tập test, vì nó loại phần dao động chung do độ khó của từng mẫu.
    """
    y_true, pred_a, pred_b = (np.asarray(v, dtype=np.int64) for v in (y_true, pred_a, pred_b))
    if not len(y_true) == len(pred_a) == len(pred_b):
        raise ValueError("Ba dãy phải cùng độ dài")
    rng = np.random.default_rng(seed)
    n = len(y_true)
    index = rng.integers(0, n, size=(n_boot, n))

    def matrices(pred: np.ndarray) -> np.ndarray:
        cell = y_true[index] * n_classes + pred[index]
        counts = np.zeros((n_boot, n_classes * n_classes), dtype=np.int64)
        np.add.at(counts, (np.arange(n_boot)[:, None], cell), 1)
        return counts.reshape(n_boot, n_classes, n_classes)

    point = (scores_from_confusion(confusion(y_true, pred_a, n_classes))[metric]
             - scores_from_confusion(confusion(y_true, pred_b, n_classes))[metric])
    samples = (scores_from_confusion(matrices(pred_a))[metric]
               - scores_from_confusion(matrices(pred_b))[metric])
    return _difference_summary(point, samples, level)


def _difference_summary(point: float, samples: np.ndarray, level: float) -> dict[str, float]:
    alpha = (1 - level) / 2
    return {"delta": float(point), "low": float(np.quantile(samples, alpha)),
            "high": float(np.quantile(samples, 1 - alpha)),
            # Tỷ lệ bản rút có chênh lệch ngược dấu với ước lượng điểm, kiểu p một phía.
            "share_opposite_sign": float(np.mean(np.sign(samples) != np.sign(point))) if point else 1.0}


def confusion(y_true: Sequence[int], y_pred: Sequence[int], n_classes: int) -> np.ndarray:
    """Confusion matrix ``[K, K]`` (hàng = thật, cột = dự đoán)."""
    cm = np.zeros((n_classes, n_classes), dtype=np.int64)
    np.add.at(cm, (np.asarray(y_true, dtype=np.int64), np.asarray(y_pred, dtype=np.int64)), 1)
    return cm


def wilson_interval(successes: int, total: int, level: float = 0.95) -> tuple[float, float]:
    """Khoảng tin cậy Wilson cho một tỷ lệ, ổn định hơn xấp xỉ chuẩn khi mẫu nhỏ như 50."""
    if total <= 0:
        raise ValueError("total phải dương")
    if not 0 <= successes <= total:
        raise ValueError("successes phải nằm trong [0, total]")
    from statistics import NormalDist

    z = NormalDist().inv_cdf(1 - (1 - level) / 2)
    p = successes / total
    centre = (p + z * z / (2 * total)) / (1 + z * z / total)
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    # Hai đầu mút đúng bằng 0 và 1 về mặt toán học; ép lại để sai số dấu phẩy động không lệch.
    low = 0.0 if successes == 0 else max(0.0, centre - half)
    high = 1.0 if successes == total else min(1.0, centre + half)
    return low, high


def seed_rule(mean_a: float, std_a: float, mean_b: float, std_b: float) -> str:
    """Quy tắc của đồ án từ Task 4.1: chênh lệch phải vượt độ lệch chuẩn lớn hơn giữa hai bên."""
    delta = mean_a - mean_b
    if abs(delta) <= max(std_a, std_b):
        return "trong độ lệch chuẩn"
    return "cao hơn" if delta > 0 else "thấp hơn"


def verdict(seed_decision: str, ci_low: float | None, ci_high: float | None,
            agreeing_metrics: int | None, other_metrics: int) -> str:
    """Gộp ba nguồn bằng chứng thành một kết luận, không để một metric duy nhất quyết định.

    1. Quy tắc độ lệch chuẩn theo seed (``seed_rule``).
    2. Khoảng tin cậy bootstrap của chênh lệch không chứa 0.
    3. Đa số metric phụ cùng dấu với Macro-F1.

    "vững" khi mọi nguồn có mặt cùng đạt. "yếu" khi quy tắc seed hoặc bootstrap đạt nhưng chưa
    đủ mọi nguồn. "không phân biệt được" khi cả quy tắc seed lẫn bootstrap đều không đạt, kể cả
    khi metric phụ cùng dấu, vì cùng dấu mà không vượt nhiễu thì chưa phải bằng chứng.
    Thiếu bootstrap thì chỉ xét hai nguồn còn lại.
    """
    checks = [seed_decision != "trong độ lệch chuẩn"]
    if ci_low is not None and ci_high is not None:
        checks.append(ci_low > 0 or ci_high < 0)
    if agreeing_metrics is not None and other_metrics:
        checks.append(agreeing_metrics * 2 > other_metrics)
    if all(checks):
        return "khác biệt vững"
    if any(checks[:2]):
        return "khác biệt yếu"
    return "không phân biệt được"
