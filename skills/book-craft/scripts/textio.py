"""Read a manuscript (docx, md, txt) as plain Markdown, and split Markdown into blocks.

Standard library only. The source file is never changed.
"""
import os
import re
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

# Invisible direction marks. The builder isolates left-to-right runs itself.
BIDI_MARKS = re.compile("[\u200e\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff]")
# Word files often hold a direction mark where a half-space belongs: «می<RLM>رود». Deleting it would weld the word.
MARK_AS_ZWNJ = re.compile("(?<=[\u0626\u0628\u062a-\u062e\u0633-\u064a\u067e\u0686\u06a9\u06af\u06cc])[\u200e\u200f]+(?=[\u0621-\u06d3])")


def clean_marks(text):
    return BIDI_MARKS.sub("", MARK_AS_ZWNJ.sub("\u200c", text))


class ManuscriptError(Exception):
    pass


ITEM = re.compile(r"- |[0-9۰-۹]{1,3}\. ")


def read(path, media_dir=None):
    """Return (markdown, notes). notes is a list of things the reader should know."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        return read_docx(path, media_dir)
    if ext in (".md", ".markdown", ".txt"):
        with open(path, "rb") as f:
            raw = f.read()
        for enc in ("utf-8-sig", "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8"):
            try:
                return raw.decode(enc).replace("\r\n", "\n").replace("\r", "\n"), []
            except UnicodeDecodeError:
                continue
        raise ManuscriptError(
            f"{path} is not UTF-8. Convert it first; for old Persian or Arabic files try windows-1256.")
    raise ManuscriptError(
        f"Cannot read {ext or 'this file'}. Save it as .docx, .md or .txt. "
        "A PDF loses paragraphs, notes and often the letter order of right-to-left text: ask for the source file.")


# ---------------------------------------------------------------- docx

def _xml(z, name):
    try:
        data = z.read(name)
    except KeyError:
        return None
    if b"<!DOCTYPE" in data[:4096]:
        raise ManuscriptError(f"{name} contains a DOCTYPE, which Word never writes. Not reading it.")
    return ET.fromstring(data)


def _heading_levels(styles):
    levels, based = {}, {}
    if styles is None:
        return levels
    for s in styles.iter(W + "style"):
        sid = s.get(W + "styleId")
        name = s.find(W + "name")
        name = (name.get(W + "val") if name is not None else "") or ""
        m = re.fullmatch(r"heading (\d)", name.strip().lower())
        out = s.find(f"{W}pPr/{W}outlineLvl")
        if m:
            levels[sid] = int(m.group(1))
        elif name.strip().lower() == "title":
            levels[sid] = 1
        elif out is not None and int(out.get(W + "val", "9")) < 6:
            levels[sid] = int(out.get(W + "val")) + 1
        b = s.find(W + "basedOn")
        if b is not None:
            based[sid] = b.get(W + "val")
    for sid in based:
        seen, cur = set(), sid
        while cur and cur not in levels and cur not in seen:
            seen.add(cur)
            cur = based.get(cur)
        if cur in levels:
            levels.setdefault(sid, levels[cur])
    return levels


def _on(rpr, tag):
    if rpr is None:
        return False
    e = rpr.find(W + tag)
    return e is not None and e.get(W + "val", "1") not in ("0", "false", "none")


class _Docx:
    def __init__(self, z, media_dir):
        self.z, self.media_dir = z, media_dir
        self.levels = _heading_levels(_xml(z, "word/styles.xml"))
        self.notes_used, self.images, self.counts = [], [], {"ins": 0, "del": 0, "marks": 0}
        rels = _xml(z, "word/_rels/document.xml.rels")
        self.rels = {r.get("Id"): r.get("Target") for r in rels} if rels is not None else {}

    def runs(self, node):
        """Yield (text, bold, italic) in reading order."""
        for e in node:
            t = e.tag
            if t == W + "r":
                yield from self.run(e)
            elif t in (M + "oMath", M + "oMathPara"):
                yield "$" + "".join(x.text or "" for x in e.iter(M + "t")) + "$", False, False
            elif t == W + "ins":
                self.counts["ins"] += 1
                yield from self.runs(e)
            elif t == W + "del":
                self.counts["del"] += 1
            elif t in (W + "hyperlink", W + "smartTag", W + "sdt", W + "sdtContent", W + "fldSimple", W + "dir", W + "bdo"):
                yield from self.runs(e)

    def run(self, r):
        rpr = r.find(W + "rPr")
        b = _on(rpr, "b") or _on(rpr, "bCs")
        i = _on(rpr, "i") or _on(rpr, "iCs")
        out = ""
        for e in r:
            if e.tag == W + "t":
                out += e.text or ""
            elif e.tag == W + "tab":
                out += " "
            elif e.tag in (W + "br", W + "cr"):
                if e.get(W + "type") not in ("page", "column"):
                    out += "\\\n"
            elif e.tag == W + "noBreakHyphen":
                out += "\u2011"
            elif e.tag == W + "sym":
                out += "[?]"  # a character that exists only in a symbol font
            elif e.tag in (W + "footnoteReference", W + "endnoteReference"):
                kind = "fn" if e.tag == W + "footnoteReference" else "en"
                self.notes_used.append((kind, e.get(W + "id")))
                out += f"[^{len(self.notes_used)}]"
            elif e.tag == W + "drawing":
                for blip in e.iter(A + "blip"):
                    out += self.image(blip.get(R + "embed"))
        n = len(BIDI_MARKS.findall(out))
        if n:
            self.counts["marks"] += n
            out = clean_marks(out)
        va = rpr.find(W + "vertAlign") if rpr is not None else None
        va = va.get(W + "val") if va is not None else ""
        if va in ("superscript", "subscript") and out.strip() and "[^" not in out:  # losing this turns 2ⁿ into 2n
            out, b, i = ("^" if va == "superscript" else "_") + "{" + out.strip() + "}", None, None
        if out:
            yield out, b, i

    def image(self, rid):
        target = self.rels.get(rid)
        if not target:
            return ""
        name = os.path.basename(target)
        self.images.append(name)
        if self.media_dir:
            os.makedirs(self.media_dir, exist_ok=True)
            try:
                data = self.z.read("word/" + target.lstrip("/").replace("word/", ""))
            except KeyError:
                return f"[?missing image {name}]"
            with open(os.path.join(self.media_dir, name), "wb") as f:
                f.write(data)
            return f"![]({os.path.basename(self.media_dir)}/{name})"
        return f"![]({name})"

    def inline(self, node, plain=False):
        merged = []
        for text, b, i in self.runs(node):
            if b is None:  # a raised or lowered part takes the emphasis of what it hangs on
                b, i = merged[-1][1:] if merged else (False, False)
            if merged and merged[-1][1:] == (b, i):
                joined = re.sub(r"([\^_])\{([^{}]*)\}\1\{([^{}]*)\}$", r"\1{\2\3}", merged[-1][0] + text)
                merged[-1] = (joined, b, i)
            else:
                merged.append((text, b, i))
        out = ""
        for text, b, i in merged:
            mark = "" if plain else ("**" if b else "") + ("*" if i else "")
            core = text.strip()
            if mark and core and not core.startswith("$") and "[^" not in core:
                lead = text[:len(text) - len(text.lstrip())]
                tail = text[len(text.rstrip()):]
                out += lead + mark + core + mark[::-1] + tail
            else:
                out += text
        return out.strip()

    def paragraph(self, p):
        ppr = p.find(W + "pPr")
        level = is_list = None
        if ppr is not None:
            st = ppr.find(W + "pStyle")
            if st is not None:
                level = self.levels.get(st.get(W + "val"))
            out = ppr.find(W + "outlineLvl")
            if level is None and out is not None and int(out.get(W + "val", "9")) < 6:
                level = int(out.get(W + "val")) + 1
            is_list = ppr.find(W + "numPr") is not None
        text = self.inline(p, plain=level is not None)
        if not text:
            return ""
        if level:
            return "#" * min(level, 6) + " " + text.replace("\\\n", " ")
        text = re.sub(r"^[•●▪◦]\s+", "- ", re.sub(r"^([0-9۰-۹]{1,3}\.)\s+", r"\1 ", text))  # markers typed by hand
        return "- " + text if is_list and not ITEM.match(text) else text

    def table(self, t):
        rows = []
        for tr in t.iter(W + "tr"):
            rows.append([" ".join(filter(None, (self.inline(p) for p in tc.iter(W + "p")))).replace("|", "\\|")
                         .replace("\\\n", " ") for tc in tr.findall(W + "tc")])
        rows = [r for r in rows if r]
        if not rows:
            return ""
        if len(rows) == 1 and len(rows[0]) == 1:  # a one-cell table is a box, not a table
            return "::: box\n" + "\n\n".join(filter(None, (self.paragraph(p) for p in t.iter(W + "p")))) + "\n:::"
        n = max(map(len, rows))
        rows = [r + [""] * (n - len(r)) for r in rows]
        lines = ["| " + " | ".join(r) + " |" for r in rows]
        lines.insert(1, "|" + " --- |" * n)
        return "\n".join(lines)

    def body(self, node):
        for e in node:
            if e.tag == W + "p":
                yield self.paragraph(e)
            elif e.tag == W + "tbl":
                yield self.table(e)
            elif e.tag in (W + "sdt", W + "sdtContent"):
                yield from self.body(e)


def read_docx(path, media_dir=None):
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        raise ManuscriptError(f"{path} is not a valid .docx (an old .doc renamed?). Open it in Word and save as .docx.")
    with z:
        doc = _xml(z, "word/document.xml")
        if doc is None:
            raise ManuscriptError(f"{path} has no word/document.xml.")
        d = _Docx(z, media_dir)
        blocks = [b for b in d.body(doc.find(W + "body")) if b]
        notes = {}
        for kind, name, tag in (("fn", "word/footnotes.xml", "footnote"), ("en", "word/endnotes.xml", "endnote")):
            root = _xml(z, name)
            if root is not None:
                for n in root.iter(W + tag):
                    notes[(kind, n.get(W + "id"))] = n
        i = 0
        while i < len(d.notes_used):
            node = notes.get(d.notes_used[i])
            i += 1
            text = " ".join(filter(None, (d.inline(p) for p in node.iter(W + "p")))) if node is not None else "[?note missing]"
            blocks.append(f"[^{i}]: {text}")
        info = []
        if d.counts["ins"] or d.counts["del"]:
            info.append(f"tracked changes: {d.counts['ins']} insertions kept, {d.counts['del']} deletions left out")
        if "word/comments.xml" in z.namelist():
            info.append(f"{len(list(_xml(z, 'word/comments.xml').iter(W + 'comment')))} Word comments are not in the text: read them in Word")
        if d.images:
            info.append(f"{len(d.images)} images")
        if d.counts["marks"]:
            info.append(f"{d.counts['marks']} invisible direction marks removed (the builder sets direction itself)")
        if not any(b.startswith("#") for b in blocks):
            info.append("no heading styles found: mark chapters with '# ' by hand before going on")
    out, prev = [], ""
    for b in blocks:  # keep list items together
        out.append(("\n" if ITEM.match(b) and ITEM.match(prev) else "\n\n") + b if out else b)
        prev = b
    return "".join(out) + "\n", info


# ---------------------------------------------------------------- blocks

def blocks(md):
    """Split Markdown into (first_line_number, text) blocks separated by blank lines."""
    out, cur, start = [], [], 1
    for n, line in enumerate(md.split("\n"), 1):
        if line.strip():
            if not cur:
                start = n
            cur.append(line)
        elif cur:
            out.append((start, "\n".join(cur)))
            cur = []
    if cur:
        out.append((start, "\n".join(cur)))
    return out


FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def plain(text):
    """Text without Markdown marks, for comparing."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(?m)^\s*(#{1,6}|[-*+>]|:::.*)\s*", "", text)
    text = re.sub(r"\{\.[a-z-]+\}", "", text)
    return re.sub(r"\s+", " ", clean_marks(re.sub(r"[*_`\\]", "", text))).strip()


def words(text):
    return re.findall("[^\\W_]+(?:[\u200c'’\\-\u064b-\u0655\u0670\u0300-\u036f]+[^\\W_]*)*", text)
