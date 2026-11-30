"""Spike for #2: compare Russian dependency parsers on a UD test sample with gold tokens.

Gold tokenization goes in, so differences come from tagging and parsing only.
Metrics:
- UAS / LAS: LAS compares the universal relation only (`acl:relcl` -> `acl`).
- root acc: share of sentences where the predicted root equals the gold root.
- nsubj->head acc: share of gold `nsubj` tokens whose head is predicted correctly.
  This is the link AIR002 (suspended predicate) needs.
- sentences/s, after warm-up, on 1 thread where the library allows it.

Usage
    python -I parser_compare.py UD_TEST.conllu N [stanza] [spacy_sm] [spacy_lg] [slovnet]

UD treebanks are downloaded separately for evaluation only and are not redistributed.
Requires: conllu, stanza (+ `stanza.download('ru')`), spacy + ru_core_news_sm/lg, natasha.
Set STANZA_DIR to the stanza model directory if it is not the default.
"""

import os
import sys
import time

import conllu

os.environ.setdefault("OMP_NUM_THREADS", "1")


def load_gold(path, n):
    sents = []
    for s in conllu.parse_incr(open(path, encoding="utf-8")):
        toks = [t for t in s if isinstance(t["id"], int)]  # skip multiword and empty nodes
        sents.append(
            {
                "words": [t["form"] for t in toks],
                "heads": [t["head"] for t in toks],
                "rels": [t["deprel"].split(":")[0] for t in toks],
            }
        )
        if len(sents) >= n:
            break
    return sents


def p_stanza():
    import stanza
    import torch

    torch.set_num_threads(1)
    nlp = stanza.Pipeline(
        "ru",
        dir=os.environ.get("STANZA_DIR", None) or stanza.resources.common.DEFAULT_MODEL_DIR,
        processors="tokenize,pos,lemma,depparse",
        tokenize_pretokenized=True,
        verbose=False,
        use_gpu=False,
    )

    def run(words):
        doc = nlp([words])
        ws = doc.sentences[0].words
        return [w.head for w in ws], [w.deprel.split(":")[0] for w in ws]

    return run


def p_spacy(name):
    def make():
        import spacy
        from spacy.tokens import Doc

        nlp = spacy.load(name)

        def run(words):
            doc = Doc(nlp.vocab, words=words)
            for _, proc in nlp.pipeline:
                doc = proc(doc)
            heads = [0 if t.head.i == t.i else t.head.i + 1 for t in doc]
            rels = [t.dep_.lower().split(":")[0] for t in doc]
            rels = ["root" if r == "root" else r for r in rels]
            return heads, rels

        return run

    return make


def p_slovnet():
    from natasha import Doc, NewsEmbedding, NewsMorphTagger, NewsSyntaxParser
    from natasha.doc import DocSent, DocToken

    emb = NewsEmbedding()
    morph = NewsMorphTagger(emb)
    syntax = NewsSyntaxParser(emb)

    def run(words):
        # Build the doc from gold tokens.
        text = " ".join(words)
        doc = Doc(text)
        toks, pos = [], 0
        for w in words:
            toks.append(DocToken(start=pos, stop=pos + len(w), text=w))
            pos += len(w) + 1
        doc.tokens = toks
        doc.sents = [DocSent(start=0, stop=len(text), text=text, tokens=toks)]
        doc.tag_morph(morph)
        doc.parse_syntax(syntax)
        heads, rels = [], []
        for t in toks:
            h = int(t.head_id.split("_")[1])
            sid_self = int(t.id.split("_")[1])
            heads.append(0 if h == 0 or h == sid_self and t.rel == "root" else h)
            rels.append(t.rel.split(":")[0])
        return heads, rels

    return run


PARSERS = {
    "stanza": p_stanza,
    "spacy_sm": p_spacy("ru_core_news_sm"),
    "spacy_lg": p_spacy("ru_core_news_lg"),
    "slovnet": p_slovnet,
}


def score(gold, pred):
    tot = uas = las = roots = nsub = nsub_ok = 0
    for g, (ph, pr) in zip(gold, pred):
        for gh, gr, h, r in zip(g["heads"], g["rels"], ph, pr):
            tot += 1
            uas += gh == h
            las += gh == h and gr == r
            if gr == "nsubj":
                nsub += 1
                nsub_ok += gh == h
        roots += g["heads"].index(0) == (ph.index(0) if 0 in ph else -1)
    return 100 * uas / tot, 100 * las / tot, 100 * roots / len(gold), 100 * nsub_ok / max(nsub, 1)


def main():
    path, n = sys.argv[1], int(sys.argv[2])
    which = sys.argv[3:] or list(PARSERS)
    gold = load_gold(path, n)
    print(f"{os.path.basename(path)}: {len(gold)} sentences, {sum(len(g['words']) for g in gold)} tokens")
    print("parser\tUAS\tLAS\troot\tnsubj->head\tsent/s\tload_s")
    for name in which:
        t0 = time.perf_counter()
        run = PARSERS[name]()
        load = time.perf_counter() - t0
        run(gold[0]["words"])
        t0 = time.perf_counter()
        pred = [run(g["words"]) for g in gold]
        dt = time.perf_counter() - t0
        u, l, r, s = score(gold, pred)
        print(f"{name}\t{u:.1f}\t{l:.1f}\t{r:.1f}\t{s:.1f}\t{len(gold) / dt:.0f}\t{load:.1f}")


if __name__ == "__main__":
    main()
