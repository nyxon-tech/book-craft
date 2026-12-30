"""Compare two versions of a manuscript.

guard(): after an edit, list everything that disappeared or appeared: numbers, names, quotations, notes, links,
         headings, whole paragraphs. An edit may drop them only on purpose.
learn(): from a raw version and the version its author approved, measure what kind of editing was approved.
"""
import collections
import difflib
import re

import lint
from textio import FA_DIGITS, blocks, plain, words

FULL = 0.999


def _paras(md):
    return [(n, plain(b), b) for n, b in blocks(md) if plain(b)]


def _norm(t):
    """Same words, whatever the spelling of digits, half-spaces and punctuation."""
    return " ".join(lint._key(w) for w in words(t.translate(FA_DIGITS)))


def align(old, new):
    """Pair paragraphs of two versions. Returns (pairs [(i, j, ratio)], lost [i], added [j])."""
    a, b = [_norm(t) for _, t, _ in old], [_norm(t) for _, t, _ in new]
    pairs, ua, ub = [], set(range(len(a))), set(range(len(b)))
    for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(m.size):
            pairs.append((m.a + k, m.b + k, 1.0))
            ua.discard(m.a + k), ub.discard(m.b + k)
    solid = {b[j].replace(" ", ""): j for j in ub}  # «پیش گفتار» and «پیشگفتار» are the same heading
    for i in sorted(ua):
        j = solid.get(a[i].replace(" ", ""))
        if j in ub:
            pairs.append((i, j, 1.0))
            ua.discard(i), ub.discard(j)
    index = collections.defaultdict(set)  # word -> new paragraphs, so that only likely partners are compared
    bags = {j: set(b[j].split()) for j in ub}
    for j, bag in bags.items():
        for w in bag:
            index[w].add(j)
    scored = []
    for i in ua:
        bag = set(a[i].split())
        hits = collections.Counter(j for w in bag for j in index.get(w, ()) if len(index[w]) < 200)
        for j, _ in hits.most_common(6):
            # share of the old paragraph still present, so an expanded paragraph still counts as kept
            x, y = a[i].split(), b[j].split()
            same = sum(m.size for m in difflib.SequenceMatcher(None, x, y, autojunk=False).get_matching_blocks())
            scored.append((same / max(1, len(x)), -abs(i / max(1, len(a)) - j / max(1, len(b))), i, j))
    for score, _, i, j in sorted(scored, reverse=True):
        if score >= 0.4 and i in ua and j in ub:
            pairs.append((i, j, min(score, FULL)))
            ua.discard(i), ub.discard(j)
    return sorted(pairs), sorted(ua), sorted(ub)


def facts(md, lang):
    """Things an edit must not lose or invent, as Counters."""
    body = re.sub(r"(?m)^\[\^[^\]]+\]:", " ", md)
    body = re.sub(r"(?m)^\s*(?:[-*+•]|[0-9۰-۹]+\.)\s+", ". ", body)  # an item starts a sentence
    body = lint.OPEN.sub(" ", body)
    index = re.findall(r"\w*[_^]\{[^}\n]*\}", body)
    t = plain(re.sub(r"[_^]\{[^}\n]*\}", "", body)).translate(FA_DIGITS).replace("٫", ".").replace("٬", ",")
    f = {
        "number": re.findall(r"\d+(?:[.,/:]\d+)*", re.sub(r"\[\^[^\]]+\]", " ", t)),
        "note": re.findall(r"\[\^[^\]]+\](?!:)", md),
        "link": re.findall(r"https?://[^\s)»”\"]+", md),
        "quotation": [_norm(q) for m in re.findall(r"[«“„]([^«»“”„]{12,}?)[»”“]|\"([^\"]{12,}?)\"|‘([^‘’]{12,}?)’(?!\w)", t) for q in m if q],
        "open question": [" ".join(q.split()) for q in lint.OPEN.findall(md)],
        "index": index,
        "formula": [re.sub(r"\s", "", x) for x in re.findall(r"\$[^$\n]+\$", md)],
        "image": re.findall(r"!\[[^\]]*\]\(([^)]+)\)", md),
    }
    if lint.base(lang) in ("fa", "ar", "ur", "ckb"):
        f["foreign word"] = re.findall(r"[A-Za-z][A-Za-z'’.-]{2,}", re.sub(r"https?://\S+|\([^)]*\.(?:png|jpe?g|webp)\)", " ", t))
    else:  # a capital inside a sentence is a name
        f["name"] = [w for w in re.findall(r"(?<=[a-zà-ÿ,;] )[A-ZÀ-ÞА-Я][\w'’-]{2,}", t)]
    return {k: collections.Counter(v) for k, v in f.items()}


def _cuts(old, new):
    """Runs of three or more words that an edit removed or replaced inside a paragraph it kept."""
    x, y = old.split(), new.split()
    key = lambda ws: [lint._key(re.sub(r"[^\w\u200c]", "", w)) for w in ws]
    return [(" ".join(x[a1:a2]), " ".join(y[b1:b2])) for op, a1, a2, b1, b2 in
            difflib.SequenceMatcher(None, key(x), key(y), autojunk=False).get_opcodes() if op in ("delete", "replace") and a2 - a1 >= 3]


def guard(old_md, new_md, lang):
    old_md, new_md = lint.fix(old_md, lang)[0], lint.fix(new_md, lang)[0]  # spelling and spacing are not losses
    fa, fb = facts(old_md, lang), facts(new_md, lang)
    # An editor's question is not the author's prose. Its lines stay, so that line numbers hold.
    old_md, new_md = (lint.OPEN.sub(lambda m: "\n" * m.group().count("\n"), t) for t in (old_md, new_md))
    old, new = _paras(old_md), _paras(new_md)
    pairs, lost, added = align(old, new)
    out = {"missing": [], "new": [], "paragraphs_missing": [], "paragraphs_new": []}
    for kind in fa:
        for item, n in (fa[kind] - fb[kind]).items():
            out["missing"].append((kind, item, n))
        for item, n in (fb[kind] - fa[kind]).items():
            out["new"].append((kind, item, n))
    out["reworded"] = [(old[i][0], x, y) for i, j, r in pairs if r < 1 for x, y in _cuts(old[i][1], new[j][1])]
    out["paragraphs_missing"] = [(old[i][0], old[i][1]) for i in lost]
    out["paragraphs_new"] = [(new[j][0], new[j][1]) for j in added]
    wa, wb = sum(len(words(t)) for _, t, _ in old), sum(len(words(t)) for _, t, _ in new)
    same = sum(1 for *_, r in pairs if r == 1.0)
    out["stats"] = dict(paragraphs_before=len(old), paragraphs_after=len(new), words_before=wa, words_after=wb,
                        growth=round((wb - wa) / max(1, wa), 3), unchanged=round(same / max(1, len(old)), 3),
                        voice={"before": voice(old_md, lang), "after": voice(new_md, lang)})
    return out


FIRST = {"fa": r"\b(?:من|ما|مرا|خودم|خودمان)\b", "en": r"\b(?:I|we|me|us|my|our|mine|ours|myself|ourselves)\b"}


def voice(md, lang):
    """Plain measures of a writer's habits. A large shift after an edit means the voice moved."""
    text = " ".join(t for _, t, b in _paras(md) if not b.startswith(("#", "|")))
    w = words(text) or [""]
    s = [x for x in re.split(r"(?<=[.!?؟…])\s+", text) if words(x)] or [""]
    lens = sorted(len(words(x)) for x in s)
    v = dict(words_per_sentence=round(len(w) / len(s), 1), median_sentence=lens[len(lens) // 2],
             letters_per_word=round(sum(map(len, w)) / len(w), 2),
             different_words=round(len(set(x.lower() for x in w[:5000])) / min(len(w), 5000), 3),
             questions_per_1000=round(len(re.findall(r"[?؟]", text)) * 1000 / len(w), 1),
             dashes_per_1000=round(len(re.findall("[—–]", text)) * 1000 / len(w), 1))
    b = lint.base(lang)
    if b in FIRST:
        v["first_person_per_1000"] = round(len(re.findall(FIRST[b], text)) * 1000 / len(w), 1)
    if b == "en":
        v["contractions_per_1000"] = round(len(re.findall(r"\w['’](?:t|s|re|ve|ll|d|m)\b", text)) * 1000 / len(w), 1)
    return v


def learn(raw_md, ok_md, lang):
    """Measure an approved edit. The agent turns this into rules; the numbers only say where to look."""
    old, new = _paras(lint.fix(raw_md, lang)[0]), _paras(lint.fix(ok_md, lang)[0])
    pairs, lost, added = align(old, new)
    subs, grown, changed = collections.Counter(), [], []
    for i, j, r in pairs:
        x, y = old[i][1].split(), new[j][1].split()
        if x == y:
            continue
        inserted = 0
        for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
            if op == "replace" and a2 - a1 <= 4 and b2 - b1 <= 4:
                subs[(" ".join(x[a1:a2]), " ".join(y[b1:b2]))] += 1
            if op != "equal":
                inserted += max(0, (b2 - b1) - (a2 - a1))
        changed.append((round(r, 2), old[i][1], new[j][1]))
        if inserted >= 4:
            grown.append((inserted, old[i][1], new[j][1]))
    rules = lambda md: collections.Counter(f["rule"] for f in lint.check(md, lang))
    ra, rb = rules(raw_md), rules(ok_md)
    heads = lambda ps: [b.split("\n")[0] for *_, b in ps if b.startswith("#")]
    ha, hb = heads(old), heads(new)
    starts = lambda ps: collections.Counter(m.group(1) for _, t, _ in ps for m in [re.match(r"([^\W\d_][^:\n]{1,24}):\s", t)] if m)
    return dict(stats=guard(raw_md, ok_md, lang)["stats"],
                substitutions=[(a, b, n) for (a, b), n in subs.most_common(60)],
                expanded=[(n, a, b) for n, a, b in sorted(grown, reverse=True)[:40]],
                changed=sorted(changed)[:80], paragraphs_added=[new[j][1] for j in added], paragraphs_removed=[old[i][1] for i in lost],
                headings_removed=[h for h in ha if h not in hb], headings_added=[h for h in hb if h not in ha],
                labels_before=starts(old).most_common(15), labels_after=starts(new).most_common(15),
                findings={k: (ra[k], rb[k]) for k in sorted(set(ra) | set(rb), key=lambda k: -abs(ra[k] - rb[k]))})
