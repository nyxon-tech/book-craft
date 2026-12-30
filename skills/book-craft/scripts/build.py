"""Turn a finished manuscript (Markdown) and book.json into a print PDF and a Word file.

PDF pages are drawn by Chrome or Edge. The browser cannot start a chapter on a right-hand (recto) page, number the
front matter apart or fill in a table of contents, so the book is printed two or three times: each pass reads where the
chapters fell and corrects the next one. The Word file has real footnotes and a contents field.
"""
import html
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import zipfile
from xml.sax.saxutils import escape as xesc

import lint
from textio import FA_DIGITS, blocks, plain

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RTL = ("fa", "ar", "ur", "ckb", "he")

# millimetres. Persian sizes come from one university press guide and vary by printer: confirm before layout.
TRIMS = {"raqi": (145, 215), "vaziri": (165, 235), "paltoi": (125, 200), "jibi": (115, 165), "kheshti": (220, 220),
         "rahli": (210, 280), "a4": (210, 297), "a5": (148, 210), "b5": (176, 250),
         "5x8": (127, 203.2), "5.5x8.5": (139.7, 215.9), "6x9": (152.4, 228.6), "7x10": (177.8, 254), "8.5x11": (215.9, 279.4)}

WORDS = {
    "fa": dict(contents="فهرست مطالب", notes="یادداشت‌ها", by=""),
    "en": dict(contents="Contents", notes="Notes", by=""),
    "ar": dict(contents="المحتويات", notes="الهوامش", by=""), "de": dict(contents="Inhalt", notes="Anmerkungen", by=""),
    "fr": dict(contents="Table des matières", notes="Notes", by=""), "es": dict(contents="Índice", notes="Notas", by=""),
    "tr": dict(contents="İçindekiler", notes="Notlar", by=""), "ru": dict(contents="Содержание", notes="Примечания", by=""),
}
FONTS = {"fa": "Vazirmatn", "ar": "Noto Naskh Arabic, Geeza Pro, Arial", "ur": "Noto Nastaliq Urdu, Geeza Pro", "": "Georgia, Times New Roman, serif"}


class BuildError(Exception):
    pass


def gutter(pages):
    """Smallest inside margin in mm (Amazon KDP's table; other printers ask for similar or more)."""
    for limit, inch in ((150, .375), (300, .5), (500, .625), (700, .75)):
        if pages <= limit:
            return inch * 25.4
    return .875 * 25.4


def load_config(path):
    with open(path, encoding="utf-8") as f:
        c = json.load(f)
    for k in ("title", "author", "lang"):
        if not c.get(k):
            raise BuildError(f"book.json needs \"{k}\"")
    known = {"title", "subtitle", "author", "lang", "trim", "publisher", "copyright", "font", "font_files", "font_size", "leading",
             "margins", "contents", "contents_depth", "opening", "half_title", "editor", "translator", "dedication", "chapter_start"}
    extra = set(c) - known
    if extra:
        raise BuildError("book.json has unknown keys: " + ", ".join(sorted(extra)))
    t = c.get("trim", "raqi" if lint.base(c["lang"]) == "fa" else "6x9")
    if isinstance(t, str):
        if t.lower() not in TRIMS:
            raise BuildError(f"unknown trim {t}: use one of {', '.join(TRIMS)} or [width_mm, height_mm]")
        t = TRIMS[t.lower()]
    c["size"] = tuple(float(x) for x in t)
    c["dir"] = "rtl" if lint.base(c["lang"]) in RTL else "ltr"
    c["words"] = dict(WORDS.get(lint.base(c["lang"]), WORDS["en"]))
    c["words"]["contents"] = c.get("contents_title", c["words"]["contents"])
    return c


# ---------------------------------------------------------------- document model

INLINE = re.compile(r"(?P<note>\[\^(?P<nid>[^\]]+)\])|(?P<img>!\[(?P<alt>[^\]]*)\]\((?P<src>[^)\s]+)\))|(?P<link>\[(?P<lt>[^\]]+)\]\((?P<href>[^)\s]+)\))"
                    r"|(?P<math>\$[^$\n]+\$)|(?P<code>`[^`\n]+`)|(?P<br>\\\n)|(?P<both>\*\*\*)|(?P<bold>\*\*)|(?P<ital>(?<!\*)\*(?!\*))|(?P<esc>\\[\\*$`\[\]|#_])")


def scripts(t):
    """Split x^{2} and a_{n} into (text, "" | "sup" | "sub") parts."""
    pos = 0
    for m in re.finditer(r"([\^_])\{([^{}]*)\}", t):
        if t[pos:m.start()]:
            yield t[pos:m.start()], ""
        yield m.group(2), "sup" if m.group(1) == "^" else "sub"
        pos = m.end()
    if t[pos:]:
        yield t[pos:], ""


def inline(text, rtl):
    """Split a paragraph into runs: (kind, text, bold, italic[, extra])."""
    if rtl:  # hold each formula as one piece before its letters' emphasis splits it: order matters more than italics
        masked, held = lint.protect(text, "fa")
        for n, h in enumerate(held):
            if "*" in h and not h.startswith(("$", "`", "![", "[^", "<!--", "http")) and h.count("**") % 2 == 0 and h.replace("**", "").count("*") % 2 == 0:
                held[n] = "$" + h.replace("*", "").replace("$", "") + "$"
        text = lint.restore(masked, held)
    out, b, i, pos = [], False, False, 0

    def put(t):
        if not t:
            return
        t = t.replace("\n", " ")
        if not rtl:
            out.append(("text", t, b, i))
            return
        masked, held = lint.protect(t, "fa")
        last = 0
        for m in lint.HELD.finditer(masked):
            if masked[last:m.start()]:
                out.append(("text", masked[last:m.start()], b, i))
            out.append(("ltr", lint.restore(m.group(), held), b, i))
            last = m.end()
        if masked[last:]:
            out.append(("text", masked[last:], b, i))

    for m in INLINE.finditer(text):
        put(text[pos:m.start()])
        pos = m.end()
        k = m.lastgroup if m.lastgroup in ("note", "img", "link", "math", "code", "br", "both", "bold", "ital", "esc") else \
            next(n for n in ("note", "img", "link") if m.group(n))
        if k == "both":
            b, i = not b, not i
        elif k == "bold":
            b = not b
        elif k == "ital":
            i = not i
        elif k == "note":
            out.append(("note", m.group("nid"), b, i))
        elif k == "img":
            out.append(("img", m.group("src"), b, i, m.group("alt")))
        elif k == "link":
            out.append(("link", m.group("lt"), b, i, m.group("href")))
        elif k == "math":
            out.append(("ltr", m.group()[1:-1], b, i))
        elif k == "code":
            out.append(("code", m.group()[1:-1], b, i))
        elif k == "br":
            out.append(("br", "", b, i))
        else:
            out.append(("text", m.group()[1:], b, i))
    put(text[pos:])
    return out


def parse(md):
    """Return (sections, notes). A section: dict(kind front|body|back, title, blocks). A block: tuple."""
    notes, body = {}, []
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    for line in md.split("\n"):
        m = re.match(r"\[\^([^\]]+)\]:\s*(.*)", line)
        if m:
            notes[m.group(1)] = m.group(2)
        else:
            body.append(line)
    sections = []

    def add(b):
        if not sections:
            sections.append(dict(kind="front", title="", blocks=[]))
        sections[-1]["blocks"].append(b)

    lines, i = body, 0
    # «|A| = |B|» also starts with a bar, so a table needs its second line of dashes
    is_table = lambda n: n + 1 < len(lines) and lines[n].strip().startswith("|") and re.fullmatch(r"\s*\|(\s*:?-{2,}:?\s*\|)+\s*", lines[n + 1])
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        m = re.match(r"(#{1,6})\s+(.*?)\s*(?:\{\.(front|back)\})?\s*$", s)
        if m:
            if len(m.group(1)) == 1:
                kind = m.group(3) or "body"
                sections.append(dict(kind=kind, title=m.group(2), blocks=[]))
            else:
                add(("h", len(m.group(1)), m.group(2)))
            i += 1
            continue
        m = re.match(r":::\s*(\w+)\s*(.*)", s)
        if m:
            j = i + 1
            while j < len(lines) and lines[j].strip() != ":::":
                j += 1
            if j == len(lines):
                raise BuildError(f"the ::: {m.group(1)} block that starts with \"{plain(' '.join(lines[i + 1:i + 2]))[:40]}\" is never closed")
            inner = lines[i + 1:j]
            if m.group(1) == "verse":
                add(("verse", [x.strip() for x in inner]))
            else:
                add(("box", m.group(1), m.group(2).strip(), [re.sub(r"^[-*] ", "• ", b) for _, b in blocks("\n".join(inner))]))
            i = j + 1
            continue
        if re.fullmatch(r"(\*\s*){3,}|-{3,}|_{3,}|⁂|#", s):
            add(("break",))
            i += 1
            continue
        if is_table(i):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", lines[i].strip().strip("|"))])
                i += 1
            head = len(rows) > 1 and all(re.fullmatch(r":?-{2,}:?", c) for c in rows[1])
            add(("table", head, [r for n, r in enumerate(rows) if not (head and n == 1)]))
            continue
        chunk = []
        while i < len(lines) and lines[i].strip() and not re.match(r"\s*(#{1,6}\s|:::)", lines[i]) and not is_table(i):
            chunk.append(lines[i].rstrip())
            i += 1
        if not chunk:  # a stray ::: or similar
            chunk = [lines[i]]
            i += 1
        text = "\n".join(chunk)
        items = re.split(r"(?m)^\s*[-*+]\s+", text)
        if re.match(r"\s*[-*+]\s+", text) and len(items) > 1:
            add(("list", False, [x.strip() for x in items[1:]]))
        elif re.match(r"\s*[0-9۰-۹]+\.\s", text):
            first = int(re.match(r"\s*([0-9۰-۹]+)", text).group(1).translate(FA_DIGITS))
            entries = [x.strip() for x in re.split(r"(?m)^\s*[0-9۰-۹]+\.\s+", text)[1:]]
            before = sections[-1]["blocks"][-1] if sections and sections[-1]["blocks"] else ("",)
            if before[0] == "list" and before[1] and before[1] + len(before[2]) == first:
                before[2].extend(entries)  # items with blank lines between them are one list
            else:
                add(("list", first, entries))
        elif text.startswith(">"):
            add(("quote", re.sub(r"(?m)^>\s?", "", text)))
        else:
            add(("p", text))
    return sections, notes


def number(n, style):
    if style == "fa":
        return "".join(chr(0x06F0 + int(c)) for c in str(n))
    if style == "abjad":  # الف ب ج د ه و ز ح ط ی یا یب …
        ones, tens = ["", "الف", "ب", "ج", "د", "ه", "و", "ز", "ح", "ط"], ["", "ی", "ک", "ل", "م", "ن", "س", "ع", "ف", "ص"]
        return tens[n // 10 % 10] + (("ا" if n > 10 and n % 10 == 1 else ones[n % 10]))
    if style == "roman":
        out = ""
        for v, s in ((100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
            while n >= v:
                out, n = out + s, n - v
        return out
    return str(n)


# ---------------------------------------------------------------- HTML and PDF

# Runs in the page before printing: a table wider than the text first may wrap its formulas, then gets smaller type.
FIT = """<script>document.fonts.ready.then(()=>{{const max={width}*96/25.4;for(const t of document.querySelectorAll("table")){{
t.style.width="max-content";if(t.offsetWidth<=max){{t.style.width="";continue}}
for(const e of t.querySelectorAll(".nw"))e.className="ltr";t.style.width="min-content";const w=t.offsetWidth;t.style.width="";t.style.maxWidth="100%";
if(w>max)t.style.fontSize=Math.max(.5,.9*max/w)+"em"}}}})</script>"""


class Html:
    def __init__(self, cfg, notes, base_dir):
        self.c, self.notes, self.dir = cfg, notes, base_dir
        self.rtl = cfg["dir"] == "rtl"
        self.used, self.heads = [], []

    def inline(self, text):
        out = ""
        for run in inline(text, self.rtl):
            kind, t, b, i = run[:4]
            put = lambda x: "".join(f"<{v}>{html.escape(p, quote=False)}</{v}>" if v else html.escape(p, quote=False) for p, v in scripts(x))
            if kind == "text":
                h = put(t)
            elif kind == "ltr":
                short = len(t) <= 34
                h = f'<bdi dir="ltr" class="{"nw" if short else "ltr"}">{put(t)}</bdi>'
            elif kind == "code":
                h = f'<code dir="ltr">{html.escape(t, quote=False)}</code>'
            elif kind == "br":
                h = "<br>"
            elif kind == "link":
                h = html.escape(t, quote=False)
            elif kind == "img":
                p = os.path.join(self.dir, t)
                if not os.path.isfile(p):
                    raise BuildError(f"image not found: {t}")
                h = f'<img src="{html.escape("file://" + os.path.abspath(p))}" alt="{html.escape(run[4])}">'
            else:
                if t not in self.notes:
                    raise BuildError(f"note [^{t}] has no text")
                self.used.append(t)
                h = f"<sup>{number(len(self.used), 'fa' if lint.base(self.c['lang']) == 'fa' else '')}</sup>"
            if b:
                h = f"<b>{h}</b>"
            if i:
                h = f"<i>{h}</i>"
            out += h
        return out

    def block(self, b):
        k = b[0]
        if k == "p":
            alone = re.fullmatch(r"\s*!\[[^\]]*\]\([^)]+\)\s*", b[1])
            if alone:
                alt = re.search(r"!\[([^\]]*)\]", b[1]).group(1)
                return f"<figure>{self.inline(b[1].strip())}" + (f"<figcaption>{self.inline(alt)}</figcaption>" if alt else "") + "</figure>"
            return f"<p>{self.inline(b[1])}</p>"
        if k == "h":
            hid = f"h{len(self.heads)}"
            self.heads.append((hid, b[1], b[2]))
            return f'<h{b[1]} id="{hid}">{self.inline(b[2])}</h{b[1]}>'
        if k == "quote":
            return "<blockquote>" + "".join(f"<p>{self.inline(p)}</p>" for p in re.split(r"\n\s*\n", b[1])) + "</blockquote>"
        if k == "list":
            fa = " class=fa" if lint.base(self.c["lang"]) == "fa" else ""
            tag = "ol" if b[1] else "ul"
            fa += f' start="{b[1]}"' if b[1] and b[1] > 1 else ""
            return f"<{tag}{fa}>" + "".join(f"<li>{self.inline(x)}</li>" for x in b[2]) + f"</{tag}>"
        if k == "table":
            rows = "".join("<tr>" + "".join(f"<{'th' if b[1] and n == 0 else 'td'}>{self.inline(c)}</{'th' if b[1] and n == 0 else 'td'}>" for c in r) + "</tr>"
                           for n, r in enumerate(b[2]))
            return f"<table>{rows}</table>"
        if k == "break":
            return '<div class="brk">⁂</div>' if not self.rtl else '<div class="brk">* * *</div>'
        if k == "verse":
            out = ""
            for line in b[1]:
                half = line.split("//")
                out += ('<div class="bayt">' + "".join(f"<span>{self.inline(h.strip())}</span>" for h in half) + "</div>") if len(half) == 2 \
                    else f'<div class="vl">{self.inline(line) or "&nbsp;"}</div>'
            return f'<div class="verse">{out}</div>'
        if k == "box":
            title = f"<b class=lab>{self.inline(b[2])}</b> " if b[2] else ""
            if b[1] == "center":
                return '<div class="center">' + "".join(f"<p>{self.inline(p)}</p>" for p in b[3]) + "</div>"
            ps = [f"<p>{(title if n == 0 else '') + self.inline(p)}</p>" for n, p in enumerate(b[3])]
            return f'<div class="box"{" lang=ar" if b[1] == "arabic" else ""}>' + "".join(ps) + "</div>"
        raise BuildError(f"unknown block {k}")

    def margins(self, pages):
        m = dict(inside=max(18.0, gutter(pages) + 6), outside=15, top=20, bottom=20)
        m.update(self.c.get("margins", {}))
        return m

    def text_width(self, pages):
        m = self.margins(pages)
        return self.c["size"][0] - m["inside"] - m["outside"]

    def css(self, labels, heads, pages):
        c = self.c
        w, h = c["size"]
        m = self.margins(pages)
        if m["inside"] < gutter(pages):
            raise BuildError(f"inside margin {m['inside']} mm is under the {gutter(pages):.1f} mm that {pages} pages need")
        font = c.get("font") or FONTS.get(lint.base(c["lang"]), FONTS[""])
        fam = ", ".join(f if f.strip() in ("serif", "sans-serif") else f'"{f.strip()}"' for f in font.split(","))
        faces = ""
        files = c.get("font_files") or ([os.path.join(SKILL, "assets/fonts/Vazirmatn-Regular.ttf"), os.path.join(SKILL, "assets/fonts/Vazirmatn-Bold.ttf")]
                                        if "Vazirmatn" in font else [])
        for n, f in enumerate(files):
            p = f if os.path.isabs(f) else os.path.join(self.dir, f)
            if not os.path.isfile(p):
                raise BuildError(f"font file not found: {f}")
            faces += f'@font-face{{font-family:"{font.split(",")[0].strip()}";src:url("file://{p}");font-weight:{700 if n else 400}}}'
        q = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
        style = lambda name, xs: f"@counter-style {name}{{system:fixed 1;symbols:{' '.join(q(x) for x in xs)};suffix:''}}"
        size = c.get("font_size", 11 if self.rtl else 11)
        start, end = ("right", "left") if self.rtl else ("left", "right")
        # the page on the recto side is :left in a right-to-left book
        inner_l, inner_r = f"margin-right:{m['inside']}mm;margin-left:{m['outside']}mm", f"margin-left:{m['inside']}mm;margin-right:{m['outside']}mm"
        return f"""{faces}
{style("folio", labels)}{style("runhead", heads)}
@page{{size:{w}mm {h}mm;margin-top:{m['top']}mm;margin-bottom:{m['bottom']}mm;
 @bottom-center{{content:counter(page,folio);font:{size - 1.5}pt {fam}}}}}
@page :left{{{inner_l};@top-left{{content:counter(page,runhead);font:{size - 2.5}pt {fam};white-space:nowrap;color:#444}}}}
@page :right{{{inner_r};@top-right{{content:counter(page,runhead);font:{size - 2.5}pt {fam};white-space:nowrap;color:#444}}}}
*{{box-sizing:border-box}}html{{font:{size}pt/{c.get('leading', 1.85 if self.rtl else 1.45)} {fam}}}body{{margin:0;text-align:justify;hyphens:{'manual' if self.rtl else 'auto'};orphans:2;widows:2}}
section{{break-before:page}}section:first-child{{break-before:auto}}
p{{margin:0;text-indent:1.4em}}h1+p,h2+p,h3+p,h4+p,.brk+p,figure+p,table+p,.box+p,.verse+p,blockquote+p,blockquote p,.box p,.center p{{text-indent:0}}
h1,h2,h3,h4{{text-align:start;line-height:1.4;break-after:avoid;hyphens:manual}}h1{{font-size:1.75em;margin:{h * .11:.0f}mm 0 10mm}}
h2{{font-size:1.25em;margin:1.7em 0 .6em}}h3{{font-size:1.08em;margin:1.3em 0 .4em}}h4{{font-size:1em;margin:1em 0 .3em}}
blockquote{{margin:1em 1.8em;font-size:.95em}}ul,ol{{margin:.6em 0;padding-inline-start:1.7em}}ol.fa{{list-style-type:persian}}li{{margin:.15em 0}}
table{{border-collapse:collapse;margin:1em auto;break-inside:avoid;font-size:.92em;line-height:1.5;text-align:start}}td,th{{border:.4pt solid #888;padding:.3em .7em}}th{{background:#eee}}
figure{{margin:1em 0;text-align:center;break-inside:avoid}}img{{max-width:100%;max-height:{h * .6:.0f}mm}}figcaption{{font-size:.88em;text-align:center}}
.box{{border:.5pt solid #777;background:#f6f6f6;padding:.7em 1em;margin:1em 0;break-inside:avoid}}.box p+p{{margin-top:.4em}}.center{{text-align:center;margin:1em 0}}
.brk{{text-align:center;margin:1.2em 0;break-after:avoid}}.verse{{margin:1.2em 0;text-align:start}}.bayt{{display:grid;grid-template-columns:1fr 1fr;gap:1.6em;break-inside:avoid}}.bayt span{{text-align-last:justify}}
.vl{{padding-inline-start:2em}}.nw{{white-space:nowrap}}sup,sub{{font-size:.68em;line-height:0}}code{{font-size:.88em}}
.title{{text-align:center;height:{h - m['top'] - m['bottom'] - 2:.1f}mm;display:flex;flex-direction:column;align-items:center}}.title .t{{font-size:2.1em;font-weight:700;line-height:1.4;margin-top:{h * .2:.0f}mm;text-align:center}}
.title .s{{font-size:1.2em;margin-top:1em}}.title .a{{font-size:1.3em;margin-top:2.6em}}.title .r{{margin-top:.8em}}.title .p{{margin-top:auto}}
.rights{{height:{h - m['top'] - m['bottom'] - 2:.1f}mm;display:flex;flex-direction:column;justify-content:flex-end;font-size:.82em;line-height:1.7;text-align:start}}
.toc a{{display:flex;color:inherit;text-decoration:none;align-items:baseline;break-inside:avoid;text-align:start}}.toc a i{{flex:1;border-bottom:.6pt dotted #888;margin:0 .5em;min-width:1.5em}}
.toc a u{{text-decoration:none;min-width:2.2em;text-align:end}}.toc .l1{{font-weight:700;margin-top:.55em}}.toc .l2{{padding-inline-start:1.4em}}.toc .l3{{padding-inline-start:2.8em}}
.toc h1{{margin-top:0}}.notes{{font-size:.86em;line-height:1.6;margin-top:2.4em;border-top:.5pt solid #888;padding-top:.8em}}.notes p{{text-indent:0;margin:.2em 0}}
.mark{{position:absolute;font-size:1px;color:transparent}}"""

    def render(self, sections, state):
        """state: blanks {section index}, toc {id: label}, labels, heads, pages"""
        c = self.c
        self.used, self.heads = [], []
        esc = lambda s: self.inline(s)
        front, main = [], []
        ids = []

        def sec(inner, sid, cls=""):
            ids.append(sid)
            blank = f'<section id="b-{sid}"></section>'.replace("></", ">&nbsp;</") if sid in state["blanks"] else ""
            return f'{blank}<section id="{sid}" class="{cls}">{inner}</section>'

        if c.get("opening"):
            front.append(sec(f'<div class="title"><div class="t" style="font-size:1.5em;font-weight:400">{esc(c["opening"])}</div></div>', "s-open"))
        if c.get("half_title", True):
            front.append(sec(f'<div class="title"><div class="t" style="font-size:1.4em">{esc(c["title"])}</div></div>', "s-half"))
        people = "".join(f'<div class="r">{esc(c[k])}</div>' for k in ("translator", "editor") if c.get(k))
        front.append(sec(f'<div class="title"><div class="t">{esc(c["title"])}</div>' + (f'<div class="s">{esc(c["subtitle"])}</div>' if c.get("subtitle") else "")
                         + f'<div class="a">{esc(c["author"])}</div>{people}' + (f'<div class="p">{esc(c["publisher"])}</div>' if c.get("publisher") else "") + "</div>", "s-title"))
        rights = c.get("copyright") or []
        front.append(sec('<div class="rights">' + "".join(f"<div>{esc(x) or '&nbsp;'}</div>" for x in rights) + "</div>", "s-rights"))
        if c.get("dedication"):
            front.append(sec(f'<div class="title"><div class="s" style="margin-top:35%">{esc(c["dedication"])}</div></div>', "s-ded"))
        for n, s in enumerate(sections):
            self.used = []
            start = len(self.heads)
            hid = f"c{n}"
            inner = f'<h1 id="{hid}">{esc(s["title"])}</h1>' if s["title"] else f'<span id="{hid}"></span>'
            self.heads.append((hid, 1, s["title"]))
            inner += "\n".join(self.block(b) for b in s["blocks"])
            if self.used:
                fa = "fa" if lint.base(c["lang"]) == "fa" else ""
                items = list(self.used)
                inner += f'<div class="notes"><b>{c["words"]["notes"]}</b>' + "".join(f"<p>{number(k, fa)}. {esc(self.notes[x])}</p>" for k, x in enumerate(items, 1)) + "</div>"
            s["heads"] = self.heads[start:]
            (front if s["kind"] == "front" else main).append(sec(inner, f"s-{n}"))
        depth = c.get("contents_depth", 2)
        toc = ""
        for hid, lv, t in self.heads:
            if t and lv <= depth:
                name = esc(re.sub(r"^[◆•■]\s*", "", t))
                toc += f'<a class="l{lv}" href="#{hid}"><span>{name}</span><i></i><u>{state["toc"].get(hid, "000")}</u></a>'
        if c.get("contents", True):
            front.append(sec(f'<div class="toc"><h1>{c["words"]["contents"]}</h1>{toc}</div>', "s-toc"))
        marks = "".join(f'<a class="mark" href="#{x}">.</a>' for x in ids + [h for h, *_ in self.heads])  # Chrome writes a destination only for a link target
        body = "".join(front) + "".join(main)
        body = body.replace('<section id="' + ids[0] + '" class="">', f'<section id="{ids[0]}" class="">{marks}', 1)
        fit = FIT.format(width=self.text_width(state["pages"]))
        self.ids = re.findall(r'<section id="(s-[\w]+)"', body)  # in the order they are printed
        return (f'<!doctype html><html lang="{c["lang"]}" dir="{c["dir"]}"><meta charset="utf-8"><title>{html.escape(plain(c["title"]))}</title>'
                f"<style>{self.css(state['labels'], state['heads'], state['pages'])}</style><body>{body}</body>{fit}</html>")


def find_chrome():
    c = [os.environ.get("CHROME_PATH"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
         "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/Applications/Chromium.app/Contents/MacOS/Chromium",
         r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
         r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
    c += [shutil.which(n) for n in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "chrome")]
    for p in c:
        if p and os.path.exists(p):
            return p
    raise BuildError("Chrome or Edge not found. Set CHROME_PATH, or build only the Word file with --docx.")


def print_pdf(chrome, page, pdf, profile, seconds=120):
    if os.path.exists(pdf):
        os.remove(pdf)
    p = subprocess.Popen([chrome, "--headless", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}", "--allow-file-access-from-files",
                          "--no-pdf-header-footer", "--generate-pdf-document-outline", f"--print-to-pdf={pdf}", "file://" + page],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=os.name != "nt")
    try:
        p.wait(seconds)
    except subprocess.TimeoutExpired:
        if os.name != "nt":
            os.killpg(p.pid, signal.SIGKILL)
        p.kill()
        raise BuildError(f"the browser did not finish in {seconds} s")
    if not os.path.exists(pdf):
        raise BuildError("the browser wrote no PDF")


def read_pdf(pdf):
    """Page count and {destination: page number} from a PDF written by Chrome."""
    with open(pdf, "rb") as f:
        d = f.read()
    objs = {int(m.group(1)): m.group(2) for m in re.finditer(rb"(?m)^(\d+) 0 obj\s(.*?)\sendobj", d, re.S)}
    root = next((int(m.group(1)) for o in objs.values() if b"/Type /Catalog" in o for m in [re.search(rb"/Pages (\d+) 0 R", o)] if m), None)
    if root is None:
        raise BuildError("cannot read the PDF the browser wrote")
    order = []

    def walk(n):
        kids = re.search(rb"/Kids \[(.*?)\]", objs[n], re.S)
        if kids and b"/Type /Pages" in objs[n]:
            for k in re.findall(rb"(\d+) 0 R", kids.group(1)):
                walk(int(k))
        else:
            order.append(n)
    walk(root)
    page = {n: i for i, n in enumerate(order, 1)}
    dests = {}
    for o in objs.values():
        for name, n in re.findall(rb"/([\w-]+) \[(\d+) 0 R /XYZ", o):
            if int(n) in page:
                dests[name.decode()] = page[int(n)]
    return len(order), dests


def build_pdf(cfg, sections, notes, base_dir, out, keep_html=None):
    h = Html(cfg, notes, base_dir)
    fa = lint.base(cfg["lang"]) == "fa"
    chrome = find_chrome()
    state = dict(blanks=set(), toc={}, labels=["0"], heads=[""], pages=200)
    tmp = tempfile.mkdtemp(prefix="book-craft-")
    recto = cfg.get("chapter_start", "recto") == "recto"
    try:
        for n in range(1, 8):
            page = os.path.join(tmp, "book.html")
            with open(page, "w", encoding="utf-8") as f:
                f.write(h.render(sections, state))
            print_pdf(chrome, page, os.path.join(tmp, "book.pdf"), os.path.join(tmp, "profile"))
            pages, dest = read_pdf(os.path.join(tmp, "book.pdf"))
            missing = [i for i in h.ids if i not in dest]
            if missing:
                raise BuildError(f"cannot find {missing[:3]} in the printed file")
            # which sections must open on a recto (odd) page
            must = [i for i in h.ids if i not in ("s-rights",) and (recto or not i[2:].isdigit())]
            blanks, shift = set(), 0
            for i in h.ids:
                at = dest[i] - sum(1 for b in state["blanks"] if h.ids.index(b) <= h.ids.index(i)) + shift
                if i in must and at % 2 == 0:
                    blanks.add(i)
                    shift += 1
            total = pages - len(state["blanks"]) + len(blanks)
            place = lambda d, owner: dest[d] - sum(1 for b in state["blanks"] if h.ids.index(b) <= h.ids.index(owner)) + sum(1 for b in blanks if h.ids.index(b) <= h.ids.index(owner))
            at = {i: place(i, i) for i in h.ids}
            first_main = next((at[f"s-{n}"] for n, s in enumerate(sections) if s["kind"] != "front"), 1)
            label = lambda p: number(p - first_main + 1, "fa" if fa else "") if p >= first_main else number(p, "abjad" if fa else "roman")
            silent = {at[i] for i in h.ids} | {at[b] - 1 for b in blanks}
            labels = ["" if p in silent and p < first_main or p in {at[b] - 1 for b in blanks} else label(p) for p in range(1, total + 1)]
            heads, k = [], ""
            starts = {at[f"s-{n}"]: s["title"] for n, s in enumerate(sections)}
            starts.update({at[i]: "" for i in h.ids if not i[2:].isdigit()})
            for p in range(1, total + 1):
                k = plain(starts[p]) if p in starts else k
                heads.append("" if p in silent or not k else (k if p % 2 else plain(cfg["title"])))
            toc = {hid: label(place(hid, f"s-{n}")) for n, s in enumerate(sections) for hid, *_ in s["heads"]}
            new = dict(blanks=blanks, toc=toc, labels=labels, heads=heads, pages=total)
            if new == state:
                break
            state = new
        else:
            raise BuildError("page positions did not settle after 7 passes")
        shutil.copy(os.path.join(tmp, "book.pdf"), out)
        if keep_html:
            shutil.copy(os.path.join(tmp, "book.html"), keep_html)
        return dict(pages=pages, passes=n, chapters={s["title"]: at[f"s-{n}"] for n, s in enumerate(sections)}, toc=toc, blanks=len(blanks))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- Word

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


def image_size(path):
    with open(path, "rb") as f:
        d = f.read()
    if d[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(d[16:20], "big"), int.from_bytes(d[20:24], "big"), "png"
    if d[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(d):
            if d[i] != 0xFF:
                i += 1
                continue
            if d[i + 1] in (0xC0, 0xC1, 0xC2):
                return int.from_bytes(d[i + 7:i + 9], "big"), int.from_bytes(d[i + 5:i + 7], "big"), "jpeg"
            i += 2 + int.from_bytes(d[i + 2:i + 4], "big")
    raise BuildError(f"{os.path.basename(path)}: the Word file takes PNG and JPEG images only")


class Docx:
    def __init__(self, cfg, notes, base_dir):
        self.c, self.notes, self.dir = cfg, notes, base_dir
        self.rtl = cfg["dir"] == "rtl"
        self.fn, self.media, self.fnids = [], {}, 0
        self.bidi = "<w:bidi/>" if self.rtl else ""

    def run(self, t, b=False, i=False, ltr=False, extra=""):
        parts = list(scripts(t))
        if any(v for _, v in parts):
            return "".join(self.run(p, b, i, ltr, extra + (f'<w:vertAlign w:val="{"superscript" if v == "sup" else "subscript"}"/>' if v else "")) for p, v in parts)
        t = re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f]", "", t)
        va = re.search(r"<w:vertAlign[^>]*/>", extra)
        va = va.group() if va else ""
        pr = extra.replace(va, "") + ("<w:b/><w:bCs/>" if b else "") + ("<w:i/><w:iCs/>" if i else "") + va + ("<w:rtl/>" if self.rtl and not ltr else "")
        return f'<w:r>{"<w:rPr>" + pr + "</w:rPr>" if pr else ""}<w:t xml:space="preserve">{xesc(t)}</w:t></w:r>'

    def inline(self, text, in_note=False, bold=False):
        out = ""
        for r in inline(text, self.rtl):
            k, t, b, i = r[:4]
            b = b or bold
            if k == "text" or k == "link":
                out += self.run(t, b, i)
            elif k == "ltr":  # marks hold the formula together and in order; no-break spaces stop it being torn at a line end
                t = t.replace(" ", "\u00a0") if len(t) <= 34 else t
                out += self.run(f"\u200e{t}\u200e" if self.rtl else t, b, i, ltr=True)
            elif k == "code":
                out += self.run(t, b, i, ltr=True, extra='<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/>')
            elif k == "br":
                out += "<w:r><w:br/></w:r>"
            elif k == "img":
                out += self.image(t, r[4])
            elif k == "note" and not in_note:
                if t not in self.notes:
                    raise BuildError(f"note [^{t}] has no text")
                self.fn.append(self.notes[t])
                out += f'<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteReference w:id="{len(self.fn) + 1}"/></w:r>'
        return out

    def image(self, src, alt):
        p = os.path.join(self.dir, src)
        if not os.path.isfile(p):
            raise BuildError(f"image not found: {src}")
        w, h, ext = image_size(p)
        if p not in self.media:
            self.media[p] = (f"rIdImg{len(self.media) + 1}", f"media/image{len(self.media) + 1}.{ext}")
        width = min(self.text_width() * 36000, w * 9525)
        cx, cy = int(width), int(width * h / w)
        n = len(self.media)
        return (f'<w:r><w:drawing><wp:inline><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{n}" name="image{n}" descr="{xesc(alt, {chr(34): "&quot;"})}"/><a:graphic>'
                f'<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{n}" name="image{n}"/><pic:cNvPicPr/></pic:nvPicPr>'
                f'<pic:blipFill><a:blip r:embed="{self.media[p][0]}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
                f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')

    def text_width(self):
        m = self.c.get("margins", {})
        return self.c["size"][0] - m.get("inside", 20) - m.get("outside", 15)

    def p(self, inner, style="", ppr=""):
        st = f'<w:pStyle w:val="{style}"/>' if style else ""
        return f"<w:p><w:pPr>{st}{ppr}</w:pPr>{inner}</w:p>"

    def block(self, b):
        k = b[0]
        if k == "p":
            pic = re.fullmatch(r"\s*!\[([^\]]*)\]\([^)]+\)\s*", b[1])
            if pic:
                return self.p(self.inline(b[1].strip()), "Centered", "<w:keepNext/>" if pic.group(1) else "") + (self.p(self.inline(pic.group(1)), "Caption") if pic.group(1) else "")
            return self.p(self.inline(b[1]))
        if k == "h":
            return self.p(self.inline(b[2]), f"Heading{b[1]}")
        if k == "quote":
            return "".join(self.p(self.inline(x), "Quote") for x in re.split(r"\n\s*\n", b[1]))
        if k == "list":
            fa = lint.base(self.c["lang"]) == "fa"
            return "".join(self.p(self.run((number(n, "fa" if fa else "") + "." if b[1] else "•") + "\u2002") + self.inline(x), "ListText") for n, x in enumerate(b[2], b[1] or 1))
        if k == "break":
            return self.p(self.run("* * *" if self.rtl else "⁂"), "Centered")
        if k == "verse":
            half = [x.split("//") for x in b[1]]
            if all(len(x) == 2 for x in half if x != [""]):
                return self.table([[c.strip() for c in x] for x in half if len(x) == 2], False, border=False)
            return "".join(self.p(self.inline(x), "Verse") for x in b[1])
        if k == "box":
            if b[1] == "center":
                return "".join(self.p(self.inline(x), "Centered") for x in b[3])
            ps = "".join(self.p((self.inline(b[2] + " ", bold=True) if b[2] and n == 0 else "") + self.inline(x), "Boxed") for n, x in enumerate(b[3]))
            return self.wrap_table(f'<w:tr><w:tc><w:tcPr><w:tcW w:w="5000" w:type="pct"/><w:shd w:val="clear" w:color="auto" w:fill="F6F6F6"/></w:tcPr>{ps or self.p("")}</w:tc></w:tr>', 1, True)
        if k == "table":
            return self.table(b[2], b[1])
        raise BuildError(f"unknown block {k}")

    def table(self, rows, head, border=True):
        n = max(len(r) for r in rows)
        out = ""
        for i, r in enumerate(rows):
            shade = '<w:shd w:val="clear" w:color="auto" w:fill="EEEEEE"/>' if head and i == 0 else ""
            out += "<w:tr><w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if head and i == 0 else "") + "</w:trPr>"
            for c in r + [""] * (n - len(r)):
                out += f'<w:tc><w:tcPr><w:tcW w:w="{5000 // n}" w:type="pct"/>{shade}</w:tcPr>{self.p(self.inline(c, bold=head and i == 0), "Cell")}</w:tc>'
            out += "</w:tr>"
        return self.wrap_table(out, n, border)

    def wrap_table(self, rows, n, border):
        edge = "".join(f'<w:{e} w:val="{"single" if border else "nil"}" w:sz="4" w:space="0" w:color="888888"/>' for e in ("top", "left", "bottom", "right", "insideH", "insideV"))
        w = int(self.text_width() / 25.4 * 1440 / n)
        return (f'<w:tbl><w:tblPr>{"<w:bidiVisual/>" if self.rtl else ""}<w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{edge}</w:tblBorders></w:tblPr>'
                f'<w:tblGrid>{f"<w:gridCol w:w={chr(34)}{w}{chr(34)}/>" * n}</w:tblGrid>{rows}</w:tbl>' + self.p("", "Cell"))

    def sect(self, fmt, restart, heads=True, last=False):
        tw = lambda mm: int(round(mm / 25.4 * 1440))
        w, h = self.c["size"]
        m = dict(inside=20, outside=15, top=20, bottom=20)
        m.update(self.c.get("margins", {}))
        ref = '<w:headerReference w:type="default" r:id="rIdHo"/><w:headerReference w:type="even" r:id="rIdHe"/><w:headerReference w:type="first" r:id="rIdHn"/>' if heads else \
            "".join(f'<w:headerReference w:type="{t}" r:id="rIdHn"/>' for t in ("default", "even", "first"))
        foot = "".join(f'<w:footerReference w:type="{t}" r:id="{"rIdF" if heads else "rIdFn"}"/>' for t in ("default", "even", "first"))
        kind = "oddPage" if self.c.get("chapter_start", "recto") == "recto" or not heads else "nextPage"
        x = (f'<w:sectPr>{ref}{foot}<w:type w:val="{kind}"/><w:pgSz w:w="{tw(w)}" w:h="{tw(h)}"/>'
             f'<w:pgMar w:top="{tw(m["top"])}" w:right="{tw(m["outside"])}" w:bottom="{tw(m["bottom"])}" w:left="{tw(m["inside"])}" w:header="{tw(10)}" w:footer="{tw(10)}" w:gutter="0"/>'
             f'<w:pgNumType w:fmt="{fmt}"{" w:start=" + chr(34) + "1" + chr(34) if restart else ""}/><w:titlePg/>{self.bidi}{"<w:rtlGutter/>" if self.rtl else ""}</w:sectPr>')
        return x if last else f"<w:p><w:pPr>{x}</w:pPr></w:p>"

    def styles(self):
        c = self.c
        font = (c.get("font") or FONTS.get(lint.base(c["lang"]), FONTS[""])).split(",")[0].strip()
        sz = int(c.get("font_size", 11) * 2)
        line = int(240 * (1.5 if self.rtl else 1.25))
        just = '<w:jc w:val="both"/>'

        def st(sid, name, ppr="", rpr="", base="Normal", nxt="Normal", q=True):
            return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/>' + (f'<w:basedOn w:val="{base}"/>' if base else "") +
                    f'<w:next w:val="{nxt}"/>{"<w:qFormat/>" if q else ""}<w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>')
        size = lambda k: f'<w:sz w:val="{int(sz * k)}"/><w:szCs w:val="{int(sz * k)}"/>'
        bold = "<w:b/><w:bCs/>"
        heads = "".join(st(f"Heading{n}", f"heading {n}", f'<w:keepNext/><w:keepLines/><w:spacing w:before="{b}" w:after="{a}" w:line="300" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="left"/><w:outlineLvl w:val="{n - 1}"/>', bold + size(k))
                        for n, k, b, a in ((1, 1.75, 1200, 480), (2, 1.25, 360, 120), (3, 1.08, 280, 80), (4, 1, 200, 60), (5, 1, 200, 60), (6, 1, 200, 60)))
        lang = c["lang"] if "-" in c["lang"] else {"fa": "fa-IR", "ar": "ar-SA", "en": "en-US"}.get(c["lang"], c["lang"])
        return (HEAD + f'<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:eastAsia="{font}" w:cs="{font}"/>{size(1)}'
                f'<w:lang w:val="{"en-US" if self.rtl else lang}" w:bidi="{lang if self.rtl else "ar-SA"}"/></w:rPr></w:rPrDefault><w:pPrDefault/></w:docDefaults>'
                f'<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/><w:pPr><w:widowControl/>{self.bidi}<w:spacing w:line="{line}" w:lineRule="auto"/><w:ind w:firstLine="300"/>{just}</w:pPr></w:style>'
                + heads + st("Title", "Title", '<w:spacing w:before="2400" w:after="240"/><w:ind w:firstLine="0"/><w:jc w:val="center"/>', bold + size(2.1))
                + st("Centered", "Centered", '<w:spacing w:before="160" w:after="160"/><w:ind w:firstLine="0"/><w:jc w:val="center"/>')
                + st("Caption", "caption", '<w:spacing w:after="200"/><w:ind w:firstLine="0"/><w:jc w:val="center"/>', size(.88))
                + st("Quote", "Quote", '<w:spacing w:before="120" w:after="120"/><w:ind w:left="500" w:right="500" w:firstLine="0"/>', size(.95))
                + st("ListText", "List Text", '<w:ind w:left="420" w:hanging="300"/>') + st("Verse", "Verse", '<w:ind w:left="500" w:firstLine="0"/><w:jc w:val="left"/>')
                + st("Boxed", "Boxed", '<w:spacing w:before="60" w:after="60"/><w:ind w:firstLine="0"/>') + st("Cell", "Cell", '<w:spacing w:line="280" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="left"/>', size(.92))
                + st("Rights", "Rights", '<w:ind w:firstLine="0"/><w:jc w:val="left"/>', size(.82)) + st("Header", "header", '<w:ind w:firstLine="0"/><w:jc w:val="left"/>', size(.78), q=False)
                + st("Footer", "footer", '<w:ind w:firstLine="0"/><w:jc w:val="center"/>', size(.86), q=False) + st("FootnoteText", "footnote text", '<w:spacing w:line="260" w:lineRule="auto"/><w:ind w:firstLine="0"/>', size(.82), q=False)
                + "".join(st(f"TOC{n}", f"toc {n}", f'<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="{int(self.text_width() / 25.4 * 1440)}"/></w:tabs><w:ind w:left="{(n - 1) * 300}" w:firstLine="0"/><w:jc w:val="left"/>', bold if n == 1 else "", q=False) for n in (1, 2, 3))
                + '<w:style w:type="character" w:styleId="FootnoteReference"><w:name w:val="footnote reference"/><w:rPr><w:vertAlign w:val="superscript"/></w:rPr></w:style></w:styles>')

    def field(self, code, shown="1"):
        r = "<w:rPr><w:rtl/></w:rPr>" if self.rtl else ""
        return (f'<w:r>{r}<w:fldChar w:fldCharType="begin"/></w:r><w:r>{r}<w:instrText xml:space="preserve"> {code} </w:instrText></w:r><w:r>{r}<w:fldChar w:fldCharType="separate"/></w:r>'
                f'<w:r>{r}<w:t>{xesc(shown)}</w:t></w:r><w:r>{r}<w:fldChar w:fldCharType="end"/></w:r>')

    def build(self, sections, out, toc=None):
        c = self.c
        fmt_front = "arabicAbjad" if lint.base(c["lang"]) == "fa" else "lowerRoman"
        brk = '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'
        x = ""
        if c.get("opening"):
            x += self.p(self.inline(c["opening"]), "Centered", '<w:spacing w:before="2600"/>') + self.sect(fmt_front, False, heads=False)
        x += self.p(self.inline(c["title"]), "Title")
        x += "".join(self.p(self.inline(c[k]), "Centered") for k in ("subtitle", "author", "translator", "editor", "publisher") if c.get(k)) + brk
        x += "".join(self.p(self.inline(r), "Rights") for r in c.get("copyright") or []) + self.sect(fmt_front, False, heads=False)
        if c.get("dedication"):
            x += self.p(self.inline(c["dedication"]), "Centered", '<w:spacing w:before="2600"/>') + self.sect(fmt_front, False, heads=False)
        parts = [s for s in sections if s["kind"] == "front"]
        main = [s for s in sections if s["kind"] != "front"]
        for s in parts:
            x += (self.p(self.inline(s["title"]), "Heading1") if s["title"] else "") + "".join(map(self.block, s["blocks"])) + self.sect(fmt_front, False)
        if c.get("contents", True):
            d = c.get("contents_depth", 2)
            entries = [(1 if lv == 1 else lv, hid, t) for s in sections for hid, lv, t in s.get("heads", []) if t and lv <= d] or \
                      [(1, "", s["title"]) for s in sections if s["title"]]
            begin = f'<w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-{d}" \\h \\z \\u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>'
            x += self.p(self.run(c["words"]["contents"], b=True), "Centered")
            for n, (lv, hid, t) in enumerate(entries):
                num = (toc or {}).get(hid, "")
                x += self.p((begin if n == 0 else "") + self.inline(t) + "<w:r><w:tab/></w:r>" + self.run(num) + ('<w:r><w:fldChar w:fldCharType="end"/></w:r>' if n == len(entries) - 1 else ""), f"TOC{lv}")
            x += self.sect(fmt_front, False)
        for n, s in enumerate(main):
            x += (self.p(self.inline(s["title"]), "Heading1") if s["title"] else "") + "".join(map(self.block, s["blocks"]))
            x += self.sect("decimal", n == 0, last=n == len(main) - 1)
        if not main:
            x += self.sect("decimal", False, last=True)
        doc = HEAD + f"<w:document {NS}><w:body>{x}</w:body></w:document>"
        fns = "".join(f'<w:footnote w:id="{n}">' + self.p('<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteRef/></w:r>' + self.run(" ") + self.inline(t, in_note=True), "FootnoteText") + "</w:footnote>"
                      for n, t in enumerate(self.fn, 2))
        foot = (HEAD + f'<w:footnotes {NS}><w:footnote w:type="separator" w:id="0"><w:p><w:r><w:separator/></w:r></w:p></w:footnote>'
                f'<w:footnote w:type="continuationSeparator" w:id="1"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>{fns}</w:footnotes>')
        part = lambda tag, inner, st: HEAD + f"<w:{tag} {NS}>{self.p(inner, st)}</w:{tag}>"
        settings = (HEAD + f'<w:settings {NS}><w:mirrorMargins/><w:evenAndOddHeaders/><w:footnotePr><w:footnote w:id="0"/><w:footnote w:id="1"/></w:footnotePr>'
                    '<w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>')
        R0 = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
        rel = lambda i, t, f: f'<Relationship Id="{i}" Type="{R0}{t}" Target="{f}"/>'
        rels = [rel("rIdS", "styles", "styles.xml"), rel("rIdSet", "settings", "settings.xml"), rel("rIdNote", "footnotes", "footnotes.xml"), rel("rIdHo", "header", "header1.xml"),
                rel("rIdHe", "header", "header2.xml"), rel("rIdHn", "header", "header3.xml"), rel("rIdF", "footer", "footer1.xml"), rel("rIdFn", "footer", "footer2.xml")] + \
               [rel(i, "image", f) for i, f in self.media.values()]
        P = "http://schemas.openxmlformats.org/package/2006/"
        over = lambda n, t: f'<Override PartName="/{n}" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{t}+xml"/>'
        types = (HEAD + f'<Types xmlns="{P}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                 '<Default Extension="png" ContentType="image/png"/><Default Extension="jpeg" ContentType="image/jpeg"/>' + over("word/document.xml", "document.main") + over("word/styles.xml", "styles")
                 + over("word/settings.xml", "settings") + over("word/footnotes.xml", "footnotes") + "".join(over(f"word/header{n}.xml", "header") for n in (1, 2, 3)) + "".join(over(f"word/footer{n}.xml", "footer") for n in (1, 2))
                 + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
        core = (HEAD + f'<cp:coreProperties xmlns:cp="{P}metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{xesc(plain(c["title"]))}</dc:title>'
                f'<dc:creator>{xesc(plain(c["author"]))}</dc:creator><dc:language>{c["lang"]}</dc:language></cp:coreProperties>')
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", types)
            z.writestr("_rels/.rels", HEAD + f'<Relationships xmlns="{P}relationships">{rel("rId1", "officeDocument", "word/document.xml")}'
                       f'<Relationship Id="rId2" Type="{P}relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>')
            z.writestr("docProps/core.xml", core)
            z.writestr("word/document.xml", doc)
            z.writestr("word/_rels/document.xml.rels", HEAD + f'<Relationships xmlns="{P}relationships">{"".join(rels)}</Relationships>')
            z.writestr("word/styles.xml", self.styles())
            z.writestr("word/settings.xml", settings)
            z.writestr("word/footnotes.xml", foot)
            z.writestr("word/header1.xml", part("hdr", self.field('STYLEREF "heading 1"', " "), "Header"))
            z.writestr("word/header2.xml", part("hdr", self.run(plain(c["title"])), "Header"))
            z.writestr("word/header3.xml", part("hdr", "", "Header"))
            z.writestr("word/footer1.xml", part("ftr", self.field("PAGE"), "Footer"))
            z.writestr("word/footer2.xml", part("ftr", "", "Footer"))
            for p, (_, f) in self.media.items():
                z.write(p, "word/" + f)
