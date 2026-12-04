"""Run from outside the checkout using the installed airlint wheel's Python."""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from airlint import check_text, load_config
from airlint.rules import REGISTRY


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    fixture = Path(__file__).with_name("224-editorial.tsv")
    with fixture.open() as stream:
        cases = list(csv.DictReader(stream, delimiter="\t"))
    output = []
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        prefix = "# Sample\n\n"
        for case in cases:
            for ext, heading in [("txt", ""), ("md", prefix)]:
                (root / f"{case['id']}.{ext}").write_text(heading + case["text"])
        for backend in ("rules", "tts"):
            exe = Path(sys.executable).with_name("airlint")
            run = subprocess.run(
                [exe, "check", "--backend", backend, "--lang", "en", "--format", "json", root],
                capture_output=True,
            )
            if run.returncode not in (0, 1):
                raise RuntimeError(run.stderr.decode())
            data = json.loads(run.stdout)
            assert len(data["texts"]) == 2 * len(cases)
            cfg = load_config(known_rules=set(REGISTRY), overrides={"duration_backend": backend})
            for case in cases:
                text = case["text"]
                pos = text.index(case["anchor"])
                for ext, shift in [("txt", 0), ("md", len(prefix))]:
                    ds = [
                        (x["rule_id"], x["start"] - shift, x["end"] - shift, x["message"])
                        for x in data["diagnostics"]
                        if Path(x["path"]).name == f"{case['id']}.{ext}"
                    ]
                    if ext == "txt":
                        api = check_text(text, lang="en", config=cfg)
                        assert ds == [(x.rule_id, x.start, x.end, x.message) for x in api]
                    same = [(i, j) for rule, i, j, _ in ds if rule == case["rule"]]
                    covered = any(i < pos + len(case["anchor"]) and pos < j for i, j in same)
                    success = covered if case["expect"] == "positive" else not same
                    output.append(
                        dict(
                            id=case["id"],
                            backend=backend,
                            format=ext,
                            rule=case["rule"],
                            expect=case["expect"],
                            success=success,
                            diagnostics=ds,
                        )
                    )
    args.output.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
