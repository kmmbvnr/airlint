import csv
import shutil
import subprocess
import sys
from pathlib import Path


def test_defects_only_evaluation_writes_report_and_csv(tmp_path):
    root = Path(__file__).resolve().parents[1]
    corpus = tmp_path / "defects"
    corpus.mkdir()
    for ext in ("txt", "yaml"):
        shutil.copy(root / "corpus" / "defects" / f"air001-11-pump-repair.{ext}", corpus)

    out = tmp_path / "reports"
    subprocess.run(
        [
            sys.executable,
            str(root / "qa/evaluate.py"),
            "--corpus",
            str(corpus),
            "--label",
            "subset",
            "--out",
            str(out),
        ],
        check=True,
    )
    (report,) = out.glob("*-subset.md")
    body = report.read_text(encoding="utf-8")
    assert "| AIR001 | 1 |" in body
    assert "| **all** | 0 | n/a |" in body
    assert "| findings/1000 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |" in body
    (per_text,) = out.glob("*-subset-texts.csv")
    with per_text.open(encoding="utf-8", newline="") as f:
        (row,) = csv.DictReader(f)
    assert (row["id"], row["section"]) == ("air001-11-pump-repair", "defects")
