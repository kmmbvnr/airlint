"""Build corpus/defects from defects_src.yaml (#3).

Each text is written once with ⟦…⟧ around the defect span(s). This script strips the markers,
computes character offsets into the clean text, checks them, and writes <id>.txt + <id>.yaml.

Usage: python -I build_defects.py   (needs PyYAML)
"""

from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
OPEN, CLOSE = "⟦", "⟧"
ALSO_OK = {
    "RHY001": ["RHY002", "RHY003"],
    "RHY004": ["PRO001"],
    "AIR001": ["AIR002"],
    "AIR002": ["AIR001"],
}


def strip_markers(marked):
    clean, spans, start = [], [], None
    for ch in marked:
        if ch == OPEN:
            if start is not None:
                raise ValueError(f"nested marker in: {marked[:60]}")
            start = len(clean)
        elif ch == CLOSE:
            if start is None:
                raise ValueError(f"unbalanced marker in: {marked[:60]}")
            spans.append([start, len(clean)])
            start = None
        else:
            clean.append(ch)
    if start is not None:
        raise ValueError(f"unclosed marker in: {marked[:60]}")
    return "".join(clean), spans


def secondary_spans(text, it):
    """Real secondary defects in a text (QA #61): located by exact substring, marked secondary."""
    out = []
    for sec in it.get("secondary", []):
        start = text.find(sec["text"])
        if start < 0:
            raise ValueError(f"{it['id']}: secondary text not found: {sec['text']!r}")
        end = start + len(sec["text"])
        out.append(
            {
                "start": start,
                "end": end,
                "rule": sec["rule"],
                "text": sec["text"],
                "secondary": True,
            }
        )
    return out


def main():
    src = yaml.safe_load((HERE / "defects_src.yaml").read_text(encoding="utf-8"))
    out = HERE.parent / "defects"
    out.mkdir(exist_ok=True)
    n = 0
    for rule, items in src.items():
        for it in items:
            text, spans = strip_markers(it["text"])
            for a, b in spans:
                assert 0 <= a < b <= len(text)
            is_control = rule == "none" or it.get("control", False)
            expected = ["none"] if is_control else [rule]
            meta = {
                "id": it["id"],
                "section": "defects",
                "source": it.get("source", "written for the airlint corpus (#3)"),
                "license": "CC0 1.0",
                "author_or_model": it.get(
                    "author_or_model", "airlint research agent (claude-opus-5-5)"
                ),
                "date": it.get("date", "2026-12-01"),
                "prompt": it.get("prompt"),
                "mode": it.get("mode", "prose"),
                "expected_defects": expected,
                "tempts_rule": it.get("tempts") if is_control else None,
                # Rules that may also fire without counting as a false positive (telegraph text is
                # pause-heavy and full of terminal falls by nature).
                "also_acceptable": sorted(
                    set(ALSO_OK.get(rule, []))
                    | set(it.get("also_acceptable", []))
                    | {s["rule"] for s in it.get("secondary", [])}
                ),
                "spans": [{"start": a, "end": b, "rule": rule, "text": text[a:b]} for a, b in spans]
                + secondary_spans(text, it),
                "note": it.get("note", ""),
            }
            if it.get("pending"):
                # Known to misfire until the named issue lands; keep as a regression check.
                meta["pending"] = it["pending"]
            (out / f"{it['id']}.txt").write_text(text + "\n", encoding="utf-8")
            (out / f"{it['id']}.yaml").write_text(
                yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=1000),
                encoding="utf-8",
            )
            n += 1
    print(f"wrote {n} defect texts")


if __name__ == "__main__":
    main()
