"""Fetch paragraphs from Russian Wikisource / Wikipedia for the airlint corpus (#3).

Usage
    python -I wiki.py search  ws|wp "query"
    python -I wiki.py paras   ws|wp "Page title"          # numbered paragraphs + revid
    python -I wiki.py excerpt ws|wp "Page title" START ID SECTION [--min 150 --max 300] [--meta k=v ...]
        writes corpus/<SECTION>/<ID>.txt and .yaml from contiguous paragraphs starting at START

Only paragraph text (<p>) is kept: no headings, notes, footnote markers or tables.
Standard library only.
"""

import argparse
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "airlint-corpus-builder/0.1 (research script)"
API = {"ws": "https://ru.wikisource.org/w/api.php", "wp": "https://ru.wikipedia.org/w/api.php"}
SITE = {"ws": "https://ru.wikisource.org/wiki/", "wp": "https://ru.wikipedia.org/wiki/"}
LICENSE = {
    "ws": "public domain (author died before 1954; Wikisource transcription)",
    "wp": "CC BY-SA 4.0 (Wikipedia contributors)",
}
CORPUS = Path(__file__).resolve().parent.parent


_last = [0.0]


def api(site, **params):
    """GET the MediaWiki API politely: >= 1.5 s between calls, back off on HTTP 429."""
    params["format"] = "json"
    params.setdefault("maxlag", 5)
    url = API[site] + "?" + urllib.parse.urlencode(params)
    for attempt in range(6):
        wait = 1.5 - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.load(r)
            if data.get("error", {}).get("code") == "maxlag":
                time.sleep(5 * (attempt + 1))
                continue
            return data
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(int(e.headers.get("Retry-After", 10 * (attempt + 1))))
    raise SystemExit("rate limited too many times")


def paragraphs(site, title):
    d = api(site, action="parse", page=title, prop="text|revid", redirects=1)
    if "error" in d:
        raise SystemExit(f"{title}: {d['error'].get('info')}")
    h = d["parse"]["text"]["*"]
    h = re.sub(r"(?s)<sup[^>]*>.*?</sup>", "", h)          # footnote markers
    h = re.sub(r"(?s)<(table|style|script)[^>]*>.*?</\1>", "", h)
    out = []
    for p in re.findall(r"(?s)<p[^>]*>(.*?)</p>", h):
        t = html.unescape(re.sub(r"<[^>]+>", "", p))
        t = re.sub(r"[ \t ]+", " ", t).strip()
        t = re.sub(r"\[\d+\]", "", t)
        if len(t) > 40 and re.search(r"[а-яё]", t):
            out.append(t)
    return d["parse"]["title"], d["parse"]["revid"], out


def words(t):
    return len(re.findall(r"\w+", t))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["search", "paras", "excerpt"])
    ap.add_argument("site", choices=["ws", "wp"])
    ap.add_argument("title")
    ap.add_argument("start", nargs="?", type=int, default=0)
    ap.add_argument("id", nargs="?")
    ap.add_argument("section", nargs="?")
    ap.add_argument("--min", type=int, default=150)
    ap.add_argument("--max", type=int, default=300)
    ap.add_argument("--meta", nargs="*", default=[])
    a = ap.parse_args()

    if a.cmd == "search":
        d = api(a.site, action="query", list="search", srsearch=a.title, srlimit=15)
        for x in d["query"]["search"]:
            print(f"{x['title']}\t{x.get('wordcount')}")
        return
    title, revid, paras = paragraphs(a.site, a.title)
    if a.cmd == "paras":
        print(f"# {title} revid={revid}")
        for i, p in enumerate(paras):
            print(f"[{i}] ({words(p)} w) {p[:160]}")
        return

    chosen, n = [], 0
    for p in paras[a.start:]:
        if n >= a.min and n + words(p) > a.max:
            break
        chosen.append(p)
        n += words(p)
    if not (a.min <= n <= a.max + 60):
        print(f"warning: excerpt has {n} words", file=sys.stderr)
    text = "\n\n".join(chosen) + "\n"
    out = CORPUS / a.section
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.id}.txt").write_text(text, encoding="utf-8")
    meta = dict(kv.split("=", 1) for kv in a.meta)
    url = SITE[a.site] + urllib.parse.quote(title.replace(" ", "_"))
    lines = [
        f"id: {a.id}",
        f"section: {a.section}",
        f"source: \"{url}\"",
        f"source_title: \"{title}\"",
        f"revision: {revid}",
        f"paragraphs: [{a.start}, {a.start + len(chosen) - 1}]",
        f"license: \"{meta.pop('license', LICENSE[a.site])}\"",
        f"author_or_model: \"{meta.pop('author', '')}\"",
        f"date: \"{meta.pop('date', '')}\"",
        "prompt: null",
        f"topic: \"{meta.pop('topic', '')}\"",
        f"words: {n}",
        f"expected_defects: [{meta.pop('expected', 'none')}]",
    ]
    for k, v in meta.items():
        lines.append(f"{k}: \"{v}\"")
    (out / f"{a.id}.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out / a.id}.txt ({n} words)")


if __name__ == "__main__":
    main()
