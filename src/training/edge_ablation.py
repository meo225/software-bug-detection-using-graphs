"""Task 5.3: ablation loại cạnh của GGNN trên Graph B.

Cùng thiết kế đo tác động như Task 4.3, không phải bài toán chọn cấu hình: bốn nhánh được đăng
ký trước cùng giả thuyết, mỗi nhánh chạy ba seed trên hai protocol, test được báo cho cả bốn.

Mọi nhánh dùng đúng cấu hình nền của nhóm đối chứng C0 ở Task 4.3, tức cấu hình L1 đã cố định
ở Task 4.2, và chỉ khác nhau ở tập loại cạnh được giữ lại. Nhánh F0 giữ đủ ba loại cạnh và
phải được huấn luyện lại trong cùng phiên với các nhánh còn lại, vì Task 4.2 cho thấy cùng cấu
hình chạy ở hai phiên khác nhau lệch tới 0,011 Macro-F1.

Bốn nhánh tạo thành thiết kế giai thừa 2 × 2 (có hoặc không CFG, có hoặc không DATA_DEP), nên
ngoài tác động riêng của từng loại cạnh còn ước lượng được tương tác giữa hai loại.
"""

from __future__ import annotations

from pathlib import Path

from . import paper_experiments
from .gcn_tuning import PROTOCOLS, SEEDS

SCOPE = paper_experiments.SCOPE  # ("ggnn", "graph_b")
BASE_ARM = "C0"  # nhánh đối chứng của Task 4.3, mang cấu hình L1 của Task 4.2
EDGE_NAMES = {0: "AST", 1: "CFG", 2: "DATA_DEP"}

#: Loại cạnh được giữ của từng nhánh. AST luôn được giữ vì nó là khung nối mọi node của hàm.
ARMS = {
    "F0": (0, 1, 2),
    "A1": (0, 2),
    "A2": (0, 1),
    "A3": (0,),
}
ARM_LABELS = {
    "F0": "F0 đủ ba loại cạnh",
    "A1": "A1 bỏ CFG",
    "A2": "A2 bỏ DATA_DEP",
    "A3": "A3 chỉ AST",
}
ARM_HYPOTHESES = {
    "F0": "Nhóm đối chứng: cấu hình L1 với đủ AST, CFG và DATA_DEP, huấn luyện lại trong cùng phiên.",
    "A1": "Nếu luồng điều khiển mang tín hiệu riêng cho CWE thì bỏ CFG làm Macro-F1 giảm so với F0.",
    "A2": "Nếu phụ thuộc dữ liệu mang tín hiệu riêng cho CWE, nhất là lỗi bộ nhớ và số học, thì bỏ "
          "DATA_DEP làm Macro-F1 giảm so với F0.",
    "A3": "Nếu cạnh ngữ nghĩa nói chung có ích thì chỉ giữ AST làm Macro-F1 giảm so với F0. Graph B bỏ "
          "hết cạnh CFG và DATA_DEP trùng đầu vào với Graph A (notebook kiểm tra điều này), nên A3 chính "
          "là GGNN-A ở cấu hình L1, ô còn thiếu khi so Graph A với Graph B ở Task 4.2.",
}


def arm_configuration(arm: str) -> dict:
    """Cấu hình của nhánh: cấu hình C0 của Task 4.3 cộng đúng một thay đổi là tập loại cạnh."""
    if arm not in ARMS:
        raise ValueError(f"Nhánh không hợp lệ: {arm!r}")
    return {**paper_experiments.arm_configuration(BASE_ARM), "edge_types": ARMS[arm]}


def arm_arguments(arm: str) -> list[str]:
    """Tham số dòng lệnh của nhánh để ghép vào lệnh gọi ``scripts/train_gnn.py``.

    F0 truyền đủ ba loại cạnh thay vì bỏ trống, để mọi nhánh đi qua cùng một đường mã lọc
    cạnh và chỉ khác nhau đúng ở tập loại cạnh.
    """
    return [*paper_experiments.arm_arguments(BASE_ARM), "--edge-types", *map(str, ARMS[arm])]


def validate_arm(directory, arm: str) -> dict:
    """Kiểm tra thư mục kết quả đúng là nhánh đã đăng ký, đủ test hai protocol và có prediction.

    Phần chung (mô hình, graph, seed, protocol, siêu tham số L1, loss, không token init) do
    ``paper_experiments.validate_arm`` kiểm tra với nhánh C0, vì mọi nhánh 5.3 mang cấu hình đó.
    """
    meta = paper_experiments.validate_arm(directory, BASE_ARM)
    recorded = meta["arguments"].get("edge_types")
    if tuple(recorded or ()) != ARMS[arm]:
        raise ValueError(f"Nhánh {arm} phải giữ đúng loại cạnh {ARMS[arm]}, đang có {recorded}")
    if not meta["arguments"].get("save_predictions") or not (Path(directory) / "predictions.csv").is_file():
        raise ValueError("Nhánh phải lưu predictions.csv để so sánh ghép cặp")
    return meta


__all__ = ["ARMS", "ARM_LABELS", "ARM_HYPOTHESES", "EDGE_NAMES", "PROTOCOLS", "SEEDS", "SCOPE",
           "arm_configuration", "arm_arguments", "validate_arm"]
