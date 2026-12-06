"""Task 5.2: dựng bảng kiểm tra nhãn thủ công cho 50 mẫu test ``project_wise``.

Mẫu được rút ngẫu nhiên đơn giản bằng ``error_analysis.select_audit_sample``, không nhìn
prediction của mô hình, nên tỷ lệ nhiễu ước lượng được là ước lượng không chệch cho tập test.
Thang kết luận giữ đúng thang của bài DiverseVul để so được với con số 60% của họ.

Đầu ra:
- ``label_audit_sheet.csv``: một dòng mỗi mẫu, các cột ``verdict``, ``cwe_match``, ``annotator``
  và ``note`` để trống cho người kiểm tra điền.
- ``label_audit_functions.md``: mã nguồn từng hàm và thông điệp commit, để đọc offline.

Ví dụ:
    python scripts/sample_label_audit.py --text-dataset data/interim/diversevul_text.jsonl.gz \
        --raw data/raw/diversevul/diversevul.jsonl \
        --metadata data/raw/diversevul/diversevul_metadata.jsonl \
        --out-dir reports/experiments/5_2_results/label_audit
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.evaluation.error_analysis import (  # noqa: E402
    AUDIT_CWE, AUDIT_VERDICTS, family_of, functions_per_commit, select_audit_sample,
)
from src.evaluation.synthesis import valid_samples  # noqa: E402

ANNOTATION_COLUMNS = ("verdict", "cwe_match", "annotator", "note")
MAX_LINES = 300  # hàm dài hơn được cắt trong tệp đọc offline, bảng vẫn ghi đủ số dòng


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--text-dataset", type=Path, required=True, help="Tệp .jsonl.gz của Task 4.5")
    p.add_argument("--raw", type=Path, required=True, help="diversevul.jsonl gốc, để lấy thông điệp commit")
    p.add_argument("--metadata", type=Path, required=True, help="diversevul_metadata.jsonl, để lấy CVE và URL")
    p.add_argument("--manifest", type=Path, default=ROOT / "data/splits/diversevul_experiment_manifest.csv")
    p.add_argument("--failed", type=Path, default=ROOT / "reports/graph/3_3_failed_samples.csv")
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--n", type=int, default=50)
    p.add_argument("--seed", type=int, default=42)
    return p.parse_args()


def read_sources(path: Path, wanted: set[str]) -> dict[str, str]:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return {r["sample_id"]: r["func"] for r in map(json.loads, handle) if r["sample_id"] in wanted}


def read_messages(path: Path, commits: set[str]) -> dict[str, str]:
    """Thông điệp commit của các commit cần dùng; lọc chuỗi trước khi parse để đọc nhanh tệp lớn."""
    found: dict[str, str] = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not any(c in line for c in commits - set(found)):
                continue
            record = json.loads(line)
            if record["commit_id"] in commits:
                found.setdefault(record["commit_id"], record.get("message") or "")
            if len(found) == len(commits):
                break
    return found


def read_metadata(path: Path, commits: set[str]) -> dict[str, dict]:
    out = {}
    with path.open(encoding="utf-8") as handle:
        for record in (json.loads(line) for line in handle if line.strip()):
            if record["commit_id"] in commits:
                out.setdefault(record["commit_id"], record)
    return out


def main() -> int:
    a = parse_args()
    if a.out_dir.exists() and any(a.out_dir.iterdir()):
        raise FileExistsError(f"Thư mục kết quả phải rỗng: {a.out_dir}")
    samples = valid_samples(a.manifest, a.failed)
    per_commit = functions_per_commit(samples)
    chosen = select_audit_sample(samples, n=a.n, seed=a.seed)
    commits = set(chosen.commit)
    sources = read_sources(a.text_dataset, set(chosen.sample_id))
    messages = read_messages(a.raw, commits)
    metadata = read_metadata(a.metadata, commits)
    missing = set(chosen.sample_id) - set(sources)
    if missing:
        raise SystemExit(f"Không tìm thấy mã nguồn của {sorted(missing)}")

    a.out_dir.mkdir(parents=True, exist_ok=True)
    rows, sections = [], []
    for row in chosen.itertuples():
        func = sources[row.sample_id]
        meta = metadata.get(row.commit, {})
        message = " ".join((messages.get(row.commit) or "").split())
        rows.append({"sample_id": row.sample_id, "project": row.project, "cwe": row.cwe,
                     "cwe_family": family_of(row.cwe), "cve": row.cve if isinstance(row.cve, str) else "",
                     "commit_url": meta.get("commit_url", ""), "bug_info": meta.get("bug_info", ""),
                     "functions_in_commit": int(per_commit[row.sample_id]),
                     "n_lines": func.count("\n") + 1, "commit_message": message[:300],
                     **{column: "" for column in ANNOTATION_COLUMNS}})
        lines = func.splitlines()
        shown = "\n".join(lines[:MAX_LINES])
        cut = f"\n\n_Đã cắt, còn {len(lines) - MAX_LINES} dòng. Xem đủ ở commit._" if len(lines) > MAX_LINES else ""
        sections.append(f"## {row.sample_id} · {row.cwe} · {row.project}\n\n"
                        f"- Commit: {meta.get('commit_url', row.commit)}\n- CVE: {rows[-1]['cve'] or 'không có'}\n"
                        f"- Thông điệp commit: {message or 'không có'}\n"
                        f"- Số hàm hợp lệ cùng commit: {rows[-1]['functions_in_commit']}\n\n"
                        f"```c\n{shown}\n```{cut}\n")

    with (a.out_dir / "label_audit_sheet.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    legend = "\n".join([f"- `verdict = {k}`: {v}" for k, v in AUDIT_VERDICTS.items()]
                       + [f"- `cwe_match = {k}`: {v}" for k, v in AUDIT_CWE.items()])
    header = (f"# Mã nguồn {len(rows)} mẫu kiểm tra nhãn thủ công (Task 5.2)\n\n"
              f"Rút ngẫu nhiên đơn giản từ test `project_wise`, seed {a.seed}, không dùng prediction.\n\n"
              f"Cách điền `label_audit_sheet.csv`:\n\n{legend}\n\n")
    (a.out_dir / "label_audit_functions.md").write_text(header + "\n".join(sections), encoding="utf-8")
    print(f"Đã ghi {len(rows)} mẫu vào {a.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
