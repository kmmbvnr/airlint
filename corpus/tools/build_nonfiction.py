"""Build corpus/human/nonfiction from Russian Wikipedia leads (#3). Reproducible.

Topics come from corpus/topics.yaml, which the ai/ section shares. Each excerpt is 150-300 words
of contiguous paragraphs, starting at the first paragraph of >= 40 words. License: CC BY-SA 4.0.
Attribution: the article URL plus the revision id (its history lists the authors).

Usage: python -I build_nonfiction.py   (needs PyYAML)
"""

import importlib.util
import re
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("wiki", HERE / "wiki.py")
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)


def clean(p):
    p = p.replace("\u0301", "")  # Wikipedia stress accents (Байка́л) would bias the stress backend
    p = re.sub(
        r"\s*\([^()]*(?:\b[а-я]{2,6}\.\s|МФА|\[|[A-Za-z]{3,})[^()]*\)", "", p
    )  # language/etymology brackets
    p = re.sub(r"\s{2,}", " ", p)
    p = re.sub(r"\s+([,.;:])", r"\1", p)
    return p.strip()


def main():
    topics = yaml.safe_load((HERE.parent / "topics.yaml").read_text(encoding="utf-8"))
    out = HERE.parent / "human" / "nonfiction"
    out.mkdir(parents=True, exist_ok=True)
    for t in topics:
        title, revid, paras = wiki.paragraphs("wp", t["wp"])
        paras = [clean(p) for p in paras]
        start = t.get("start", next((i for i, p in enumerate(paras) if wiki.words(p) >= 40), 0))
        chosen, n = [], 0
        for p in paras[start:]:
            if n >= 150 and n + wiki.words(p) > 300:
                break
            chosen.append(p)
            n += wiki.words(p)
        text = "\n\n".join(chosen)
        if n > 360:
            sents = re.split(r"(?<=[.!?…])\s+", text)
            text, n = "", 0
            for s in sents:
                if n >= 150 and n + wiki.words(s) > 300:
                    break
                text += (" " if text else "") + s
                n += wiki.words(s)
        wid = f"nf-{t['key']}"
        (out / f"{wid}.txt").write_text(text.strip() + "\n", encoding="utf-8")
        url = wiki.SITE["wp"] + wiki.urllib.parse.quote(title.replace(" ", "_"))
        (out / f"{wid}.yaml").write_text(
            "\n".join(
                [
                    f"id: {wid}",
                    "section: human/nonfiction",
                    f"topic: {t['key']}",
                    f'source: "{url}"',
                    f'source_title: "{title}"',
                    f"revision: {revid}",
                    f'permalink: "https://ru.wikipedia.org/w/index.php?oldid={revid}"',
                    f"paragraphs_from: {start}",
                    'license: "CC BY-SA 4.0 (Wikipedia contributors; attribution via permalink history)"',
                    'author_or_model: "Wikipedia contributors"',
                    'date: "2026-12-01 (revision fetched)"',
                    "prompt: null",
                    f"words: {n}",
                    "expected_defects: [none]",
                    'note: "encyclopedic register; bracketed etymology/foreign-term notes and U+0301 stress accents were removed"',
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"wrote {wid} ({n} words, from paragraph {start})")


if __name__ == "__main__":
    main()
