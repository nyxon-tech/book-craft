#!/usr/bin/env python3
"""book-craft: read, check, correct, compare and lay out a book manuscript.

  book.py read   source.docx -o manuscript.md            Word to Markdown, images beside it
  book.py check  manuscript.md --lang fa [--json]        mechanical findings, exit 1 while errors remain
  book.py fix    manuscript.md --lang fa -o fixed.md     corrections that cannot change meaning (--digits: Persian digits)
  book.py guard  before.md after.md --lang fa            what an edit lost, added or shifted; exit 1 if something is missing
  book.py learn  raw.docx approved.docx --lang fa -o learned.md     measure an edit the author approved
  book.py build  manuscript.md book.json -o out/         PDF and Word (--docx or --pdf for one of them)

No file is ever overwritten by its own correction, and nothing leaves this computer.
"""
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
if sys.version_info < (3, 9):
    sys.exit("book-craft needs Python 3.9 or newer")
import build  # noqa: E402
import compare  # noqa: E402
import lint  # noqa: E402
import textio  # noqa: E402


def write(path, text, force=False):
    if os.path.exists(path) and not force:
        sys.exit(f"{path} exists. Choose another name, or pass --force to replace it.")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def load(path, media=None):
    text, info = textio.read(path, media)
    for i in info:
        print("note:", i, file=sys.stderr)
    return text


def cmd_read(a):
    media = os.path.splitext(a.out)[0] + "-media"
    text = load(a.source, media)
    write(a.out, text, a.force)
    print(f"{a.out}: {len(textio.words(textio.plain(text)))} words, {sum(1 for _, b in textio.blocks(text) if b.startswith('#'))} headings")


def cmd_check(a):
    found = lint.check(load(a.manuscript), a.lang)
    errors = [f for f in found if f["severity"] == "error"]
    if a.json:
        print(json.dumps(found, ensure_ascii=False, indent=1))
    else:
        by = collections.defaultdict(list)
        for f in found:
            by[(["error", "choice", "look"].index(f["severity"]), f["rule"])].append(f)
        for (_, rule), fs in sorted(by.items(), key=lambda x: (x[0][0], -len(x[1]))):
            print(f"\n{fs[0]['severity'].upper()}  {rule}  ×{len(fs)}{'  (fix does this)' if fs[0]['fixable'] else ''}")
            for f in fs[:a.show]:
                where = f"line {f['line']}: " if f["line"] else ""
                print(f"   {where}{f['text']}   — {f['message']}")
            if len(fs) > a.show:
                print(f"   … {len(fs) - a.show} more (--show {len(fs)})")
        print(f"\n{len(errors)} errors, {sum(f['severity'] == 'choice' for f in found)} choices, {sum(f['severity'] == 'look' for f in found)} to look at")
    return 1 if errors else 0


def cmd_fix(a):
    src = load(a.manuscript)
    if os.path.abspath(a.out) == os.path.abspath(a.manuscript):
        sys.exit("fix never writes over its source: choose another name")
    text, counts = lint.fix(src, a.lang, digits=a.digits)
    write(a.out, text, a.force)
    for k, n in counts.most_common():
        print(f"{n:6}  {k}")
    print(f"{a.out}: {sum(counts.values())} corrections")


def cmd_guard(a):
    g = compare.guard(load(a.before), load(a.after), a.lang)
    if a.json:
        print(json.dumps(g, ensure_ascii=False, indent=1))
    else:
        s = g["stats"]
        print(f"words {s['words_before']} → {s['words_after']} ({s['growth']:+.1%}), {s['unchanged']:.0%} of paragraphs keep every word")
        for k in s["voice"]["before"]:
            print(f"   {k}: {s['voice']['before'][k]} → {s['voice']['after'][k]}")
        for key, title in (("missing", "MISSING after the edit"), ("new", "NEW: check each one has a source")):
            if g[key]:
                print(f"\n{title}")
                for kind, item, n in g[key][:a.show]:
                    print(f"   {kind}: {item[:100]}" + (f" ×{n}" if n > 1 else ""))
                if len(g[key]) > a.show:
                    print(f"   … {len(g[key]) - a.show} more")
        for key, title in (("paragraphs_missing", "PARAGRAPHS with no match in the new version (line in the old one)"),
                           ("paragraphs_new", "PARAGRAPHS with no match in the old version")):
            if g[key]:
                print(f"\n{title}: {len(g[key])}")
                for n, t in g[key][:a.show]:
                    print(f"   line {n}: {t[:110]}")
        if g["reworded"]:
            print(f"\nREWORDED inside a paragraph (three words or more): {len(g['reworded'])}")
            for n, x, y in g["reworded"][:a.show]:
                print(f"   line {n}: {x[:90]}  →  {y[:90] or '(cut)'}")
            if len(g["reworded"]) > a.show:
                print(f"   … {len(g['reworded']) - a.show} more (--show {len(g['reworded'])})")
    return 1 if g["missing"] or g["paragraphs_missing"] else 0


def cmd_learn(a):
    d = compare.learn(load(a.raw), load(a.approved), a.lang)
    s = d["stats"]
    v = s["voice"]
    md = ["# What the approved version changed", "",
          "Measured by `book.py learn`. Read the examples, then write the rules yourself: a count is not a rule.",
          "This file quotes the manuscript. Keep it with the author's files, not in a public place.", "", "## Size", "",
          f"- words: {s['words_before']} → {s['words_after']} ({s['growth']:+.0%})", f"- paragraphs that keep every word: {s['unchanged']:.0%}",
          f"- paragraphs added: {len(d['paragraphs_added'])}, removed: {len(d['paragraphs_removed'])}", "", "## Voice", "", "| measure | raw | approved |", "| --- | --- | --- |"]
    md += [f"| {k} | {v['before'][k]} | {v['after'][k]} |" for k in v["before"]]
    md += ["", "## Mechanical findings", "", "| rule | raw | approved |", "| --- | --- | --- |"] + [f"| {k} | {x} | {y} |" for k, (x, y) in d["findings"].items()]
    cell = lambda t: t.replace("|", "\\|")
    md += ["", "## Replacements", "", "| raw | approved | times |", "| --- | --- | --- |"] + [f"| {cell(x)} | {cell(y)} | {n} |" for x, y, n in d["substitutions"]]
    md += ["", "## Headings", ""] + [f"- removed: {h}" for h in d["headings_removed"]] + [f"- added: {h}" for h in d["headings_added"]]
    md += ["", "## Labels at the start of a paragraph", "", "- raw: " + ", ".join(f"{k} {n}" for k, n in d["labels_before"]), "- approved: " + ", ".join(f"{k} {n}" for k, n in d["labels_after"])]
    md += ["", "## Expanded paragraphs", ""] + [f"- {x}\n  → {y}" for _, x, y in d["expanded"]]
    md += ["", "## Most rewritten paragraphs", ""] + [f"- ({r}) {x}\n  → {y}" for r, x, y in d["changed"][:40]]
    md += ["", "## Paragraphs removed", ""] + [f"- {t}" for t in d["paragraphs_removed"]] + ["", "## Paragraphs added", ""] + [f"- {t}" for t in d["paragraphs_added"]]
    write(a.out, "\n".join(md) + "\n", a.force)
    print(f"{a.out}: {len(d['changed'])} changed, {len(d['paragraphs_added'])} added, {len(d['paragraphs_removed'])} removed")


def cmd_build(a):
    md = load(a.manuscript)
    cfg = build.load_config(a.config)
    left = [f for f in lint.check(md, cfg["lang"]) if f["rule"] in ("placeholder", "note-missing", "duplicate-paragraph", "chapter-number")]
    if left and not a.draft:
        for f in left[:10]:
            print(f"line {f['line']}: {f['text']} — {f['message']}")
        sys.exit("not ready to print. Resolve these, or pass --draft.")
    sections, notes = build.parse(md)
    if not any(s["kind"] == "body" for s in sections):
        sys.exit("no chapters: mark each one with '# ' at the start of the line")
    base = os.path.dirname(os.path.abspath(a.manuscript))
    there = [f for f, skip in (("book.pdf", a.docx), ("book.docx", a.pdf)) if not skip and os.path.exists(os.path.join(a.out, f))]
    if there and not a.force:
        sys.exit(f"{a.out} already holds {' and '.join(there)}. Choose another folder, or pass --force to replace.")
    os.makedirs(a.out, exist_ok=True)
    toc = None
    if not a.docx:
        pdf = os.path.join(a.out, "book.pdf")
        info = build.build_pdf(cfg, sections, notes, base, pdf, os.path.join(a.out, "book.html") if a.html else None)
        toc = info["toc"]
        print(f"{pdf}: {info['pages']} pages, {cfg['size'][0]:g} × {cfg['size'][1]:g} mm, {info['blanks']} blank, {info['passes']} passes")
        if info["blanks"] * 4 > info["pages"]:
            print('   many blank pages for so short a book: "chapter_start": "any" in book.json removes those between chapters')
    if not a.pdf:
        out = os.path.join(a.out, "book.docx")
        build.Docx(cfg, notes, base).build(sections, out, toc)
        print(f"{out}: written. In Word, update the contents field once (right click, Update Field)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *pos, out=False, lang=True):
        s = sub.add_parser(name)
        for x in pos:
            s.add_argument(x)
        if out:
            s.add_argument("-o", "--out", required=True)
            s.add_argument("--force", action="store_true", help="replace the output file")
        if lang:
            s.add_argument("--lang", required=True, help="fa, en-US, en-GB, ar, de, es, fr, ru, tr; others get the general checks")
        s.set_defaults(fn=fn)
        return s
    add("read", cmd_read, "source", out=True, lang=False)
    for name, fn, pos in (("check", cmd_check, ["manuscript"]), ("guard", cmd_guard, ["before", "after"])):
        s = add(name, fn, *pos)
        s.add_argument("--json", action="store_true")
        s.add_argument("--show", type=int, default=6 if name == "check" else 30)
    add("fix", cmd_fix, "manuscript", out=True).add_argument("--digits", action="store_true", help="turn Latin digits in Persian sentences into Persian digits")
    add("learn", cmd_learn, "raw", "approved", out=True)
    s = add("build", cmd_build, "manuscript", "config", out=True, lang=False)
    for f in ("docx", "pdf", "draft", "html"):
        s.add_argument("--" + f, action="store_true")
    a = p.parse_args()
    try:
        sys.exit(a.fn(a) or 0)
    except (textio.ManuscriptError, build.BuildError, FileNotFoundError, json.JSONDecodeError) as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main()
