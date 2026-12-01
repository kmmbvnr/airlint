"""Check the gold stress of stress_hard.tsv against Russian Wiktionary (#19).

For every scored word whose category is not `reg` or `name`, fetch the rendered ru.wiktionary page
of its lemma and look for the stressed form: `зам+ок` becomes `замо́к` (U+0301 after the vowel),
and ё-words are searched as written. A word with alternatives passes only if every alternative is found.
This confirms that the stressed form EXISTS in the dictionary. It does not confirm the
homograph sense, which is the annotator's decision (see the notes column).

Usage: python -I verify_gold_wiktionary.py stress_hard.tsv > output/verify_gold_wiktionary.txt
Standard library only. Pages are cached in ./.wikt_cache (git-ignored).
"""

import csv
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = "airlint-research/0.1 (stress benchmark script)"
CACHE = Path(__file__).resolve().parent / ".wikt_cache"
VOWELS = "аеёиоуыэюя"


def fetch(lemma):
    CACHE.mkdir(exist_ok=True)
    f = CACHE / (urllib.parse.quote(lemma, safe="") + ".txt")
    if f.exists():
        return f.read_text(encoding="utf-8")
    url = "https://ru.wiktionary.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "parse", "page": lemma, "prop": "text", "format": "json", "redirects": 1})
    for attempt in range(5):
        time.sleep(1.5)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                d = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(10 * (attempt + 1))
    text = "" if "error" in d else d["parse"]["text"]["*"]
    text = html.unescape(re.sub(r"<[^>]+>", " ", text)).lower()
    f.write_text(text, encoding="utf-8")
    return text


def accented(gold):
    # "зам+ок" -> "замо́к"
    return re.sub(r"\+([" + VOWELS + "])", lambda m: m.group(1) + "́", gold)


def main():
    rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8"), delimiter="\t"))
    ok = bad = 0
    for r in rows:
        for gold, cat, lemma in zip(r["expected_stress"].split(), r["categories"].split(), r["lemmas"].split()):
            if cat in ("reg", "name") or lemma == "-":
                continue
            page = fetch(lemma)
            forms = [accented(g) for g in gold.split("/")]
            found = [f for f in forms if f in page]
            status = "OK " if len(found) == len(forms) else "MISSING"
            ok += status == "OK "
            bad += status != "OK "
            print(f"{status}\t{r['id']}\t{cat}\t{lemma}\t{' / '.join(forms)}\t{'' if page else '(no page)'}")
    print(f"\nverified {ok}, missing {bad}")


if __name__ == "__main__":
    main()
