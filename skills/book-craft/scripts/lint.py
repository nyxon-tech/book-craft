"""Mechanical checks and safe corrections for a manuscript.

Three severities:
  error   almost always wrong; most have an automatic correction
  choice  two accepted forms are mixed; the style sheet must pick one
  look    a human reader should decide; never corrected automatically

Only corrections that cannot change meaning are automatic. Text inside code, $formula$, links,
comments and ::: raw / ::: arabic blocks is never touched.
"""
import collections
import re

from textio import words

FA = "\u0621-\u063a\u0641-\u064a\u066e-\u06d3\u06d5\u06ee-\u06ef\u06fa-\u06ff"  # Arabic-script letters
Z = "\u200c"
NB, NNB = "\u00a0", "\u202f"
PROTECT = re.compile(
    r"^:::[ ]*(?:raw|arabic)\b.*?^:::[ ]*$|^```.*?^```[ ]*$|<!--.*?-->|`[^`\n]+`|\$[^$\n]+\$"
    r"|!\[[^\]]*\]\([^)]*\)|(?<=\])\([^)\s]*\)|\[\^[^\]]+\]|\{[.#][^}]*\}|https?://[^\s)»”\"]+|[\w.+-]+@[\w-]+\.[\w.]+",
    re.M | re.S)
# Held text is replaced by a token made only of private-use characters, so that no rule can match inside it.
HELD = re.compile("\ue000([\ue010-\ue019]+)\ue001")
_num = str.maketrans("0123456789", "".join(chr(0xE010 + i) for i in range(10)))
_unnum = {0xE010 + i: str(i) for i in range(10)}


def _token(i):
    return "\ue000" + str(i).translate(_num) + "\ue001"


def _index(s):
    return int(s.translate(_unnum))


Rule = collections.namedtuple("Rule", "name severity pattern fix message")


def _join(m):
    """Half-space, or nothing after a letter that never joins the next one (Academy: «بی‌فاصله»)."""
    return "" if m.string[m.start() - 1] in "اآدذرزژو" else Z


def R(name, severity, pattern, fix, message, flags=0):
    return Rule(name, severity, re.compile(pattern, flags), fix, message)


# An open question, of any length, on one line or several. `build` refuses to print while one is left, so this is
# searched in the text as written: a formula, a verse or a protected block must not hide it.
OPEN = re.compile(r"\[[ \t]*[?؟](?:[^\]\n]|\n(?!\s*\n))*\]?")
STUB = re.compile(r"\b(?:TODO|TBD|FIXME|TK|lorem ipsum)\b", re.I)
CODE = re.compile(r"^```.*?^```[ ]*$|<!--.*?-->|`[^`\n]+`|https?://\S+", re.M | re.S)

# ------------------------------------------------------------ rules for every language
COMMON = [
    R("double-space", "error", r"(?<=\S)  +(?=\S)", " ", "more than one space"),
    R("repeated-word", "look", rf"(?<![\w{Z}])([^\W\d_]{{2,}})\s+\1(?![\w{Z}])", None, "word repeated"),
    R("repeated-mark", "look", r"[!؟?]{2,}|،،|,,|؛؛|;;", None, "repeated punctuation mark"),
]

# Verbs common enough to recognise when «می» is glued to them. «میدانی» is left out: it is also "of the field".
_PRESENT = """کن شو ده خواه رو گیر گوی دان توان بین آی آور خور زن رس ساز بر نویس مان کش گذار گذر خوان شناس فرست فروش خر دار پرس
افت انداز ریز بند گرد کوش نشین ایست جوش چین پز شکن ترس فهم پذیر آموز یاب افزای چرخ دوز خند لرز""".split()
_PAST = """کرد شد داد خواست رفت گرفت گفت دانست توانست دید آمد آورد خورد زد رسید ساخت برد نوشت ماند کشید گذاشت گذشت خواند شناخت
فرستاد فروخت خرید داشت پرسید افتاد انداخت ریخت بست گشت کوشید نشست ایستاد جوشید چید پخت شکست ترسید فهمید پذیرفت آموخت یافت
افزود بود چرخید دوخت خندید لرزید""".split()
_PARTICIPLE = "(?:" + "|".join(v for v in _PAST if v != "خورد") + ")ه"  # «می خورده» can mean "having drunk wine"
_VERB = f"(?:(?:{'|'.join(_PRESENT)})(?:م|ی|د|یم|ید|ند)|(?:{'|'.join(_PAST)})(?:م|ی|یم|ید|ند)?|{_PARTICIPLE})"
_TANVIN = """مثلا اصلا کاملا واقعا حتما معمولا مخصوصا خصوصا تقریبا فعلا قبلا بعدا دقیقا ظاهرا احتمالا عمدتا نسبتا اولا ثانیا غالبا
قطعا صرفا لطفا عملا طبعا کلا اساسا شخصا مستقیما مجددا عموما ابدا اتفاقا نهایتا""".split()

FA_WORDS = {  # word or phrase: what to weigh. All are advice, never automatic.
    r"می[\u200c ]?باش(?:د|ند|یم|ید|م)": "often plain «است/هستند» reads better",
    r"توسط": "check for a translated passive: name the doer as subject if you can",
    r"لازم به ذکر است(?: که)?|شایان ذکر است(?: که)?|قابل ذکر است(?: که)?": "filler: usually delete",
    r"در رابطه با": "often «دربارهٔ» or «برای»",
    r"نقطه[\u200c ]نظرات?": "«نظر» or «دیدگاه»",
    r"بر علیه": "«علیه» or «بر ضد»",
    r"(?:گاه|ناچار|دوم|سوم|خواهش|تلفن|زبان|جان)اً": "tanvin on a Persian word: «گاهی، به‌ناچار، دوم، …»",
    r"به عنوان مثال": "«مثلاً» or «برای مثال»; choose one",
    r"بنام": "«به نام», unless it means famous",
    r"یک (?:دوم|سوم|چهارم|پنجم|ششم|هفتم|هشتم|نهم|دهم)": "a fraction takes a half-space: «یک‌سوم»",
    r"پیش گفتار": "«پیشگفتار»",
    r"(?:میلی|سانتی)متر": "«میلی‌متر، سانتی‌متر»",
    r"میدانی": "«می‌دانی» if it is the verb; correct if it means of the field",
    r"مورد [\u0600-\u06ff\u200c]+ قرار (?:می[\u200c ]?)?(?:گرفت|گیر|داد|ده)[\u0600-\u06ff]*": "long verb phrase: try the simple verb",
    r"اقدام به [\u0600-\u06ff\u200c]+ (?:کرد|نمود|می)[\u0600-\u06ff\u200c]*": "long verb phrase: try the simple verb",
    r"(?:می[\u200c ]?)?نمای(?:د|ند|یم|م)|نمود(?:ه|ند|م|یم)?": "bookish «نمودن»; «کردن» unless the voice wants it",
}

FA_RULES = [
    R("fa-arabic-letter", "error", r"[يكىە]", lambda m: {"ي": "ی", "ك": "ک", "ى": "ی", "ە": "ه"}[m.group()],
      "Arabic or Kurdish code point in Persian text"),
    R("fa-arabic-digit", "error", r"[٠-٩]", lambda m: chr(ord(m.group()) - 0x0660 + 0x06F0), "Arabic digit; Persian digits are U+06F0 to U+06F9"),
    R("fa-tatweel", "error", rf"(?<=[{FA}])(?<!ه)ـ+(?=[{FA}])", "", "letter stretched by hand: justification belongs to layout"),
    R("fa-zwnj-junk", "error", rf"{Z}{{2,}}", Z, "half-space typed twice"),
    R("fa-zwnj-edge", "error", rf"{Z}+(?=[\s.،؛:!؟»)\]])|(?<=[\s«(\[]){Z}+", "", "half-space at the edge of a word does nothing"),
    # The next word must end like a verb, so «می ناب» and «می و معشوق» (wine) stay.
    R("fa-mi", "error", rf"(?<![{FA}{Z}])(ن?می) (?=[{FA}]+[مدتی](?![{FA}{Z}]))", rf"\1{Z}", "«می/نمی» joins its verb with a half-space"),
    R("fa-mi-participle", "error", rf"(?<![{FA}{Z}])(ن?می) (?={_PARTICIPLE}(?![{FA}]))", rf"\1{Z}", "«می/نمی» joins its verb with a half-space"),
    R("fa-mi-glued", "error", rf"(?<![{FA}{Z}])(?!میدانی(?![{FA}]))(ن?می)(?={_VERB}(?![{FA}]))", rf"\1{Z}", "«می/نمی» is glued to its verb: «می‌رسد»"),
    R("fa-tanvin", "error", rf"(?<![{FA}{Z}])({'|'.join(_TANVIN)})(?![{FA}{Z}\u064b])", "\\1\u064b", "tanvin is written: «مثلاً»"),
    R("fa-ee", "error", rf"(?<=[{FA}]ه)[ {Z}]ئی(?![{FA}{Z}])", Z + "ای", "«ه ئی» is written «ه‌ای»"),
    R("fa-ha", "error", rf"(?<=[{FA}]) (?=ها(?:ی|یی|یم|یت|یش|یمان|یتان|یشان)?(?![{FA}{Z}]))", lambda m: _join(m), "plural «ها» joins its noun with a half-space"),
    R("fa-tarin", "error", rf"(?<=[{FA}]) (?=ترین(?![{FA}{Z}]))", lambda m: _join(m), "«ترین» joins its adjective with a half-space"),
    R("fa-tar", "look", rf"(?<=[{FA}]) تر(?![{FA}{Z}])", None, "«تر» as a suffix needs a half-space; «تر» meaning wet does not"),
    R("fa-e-ezafe-space", "error", rf"(?<=[{FA}]ه) ی(?![{FA}{Z}])", Z + "ی", "«ه ی» written with a full space"),
    R("fa-ha-ye", "error", rf"(?<=ها)[ {Z}]ی(?![{FA}{Z}])", "ی", "«ها ی» is written «های»"),
    R("fa-verb-ending", "error", rf"(?<=[{FA}]ه) (?=(?:اند|ایم|اید)(?![{FA}{Z}]))", Z, "«‌اند، ‌ایم، ‌اید» join the word before with a half-space"),
    R("fa-ending", "look", rf"(?<=[{FA}]ه) (?:ام|ای)(?![{FA}{Z}])", None, "«‌ام، ‌ای» as an ending needs a half-space; «ای» of address does not"),
    R("fa-latin-mark", "error", rf"(?<=[{FA}۰-۹»)]) ?([,;?])(?=\s|$|[»){FA}])", lambda m: {",": "،", ";": "؛", "?": "؟"}[m.group(1)],
      "Latin punctuation after Persian text", re.M),
    R("fa-space-before", "error", rf"(?<=[{FA}۰-۹»)\]\ue001]) +(?=[،؛:!؟](?!\w))|(?<=[{FA}۰-۹»)\]\ue001]) +(?=\.(?:\s|$))", "", "space before a punctuation mark", re.M),
    R("fa-space-after", "error", rf"(?<=[،؛؟])(?=[{FA}۰-۹«(])|(?<=[{FA}]{{2}}[.:!])(?=[{FA}]{{2}})", " ", "no space after a punctuation mark"),
    R("fa-guillemet-in", "error", r"(?<=«)[ \t]+|[ \t]+(?=»)", "", "space inside « »"),
    R("fa-guillemet-out", "error", rf"(?<=[{FA}])(?=«)|(?<=»)(?=[{FA}])(?!ها|ی(?![{FA}]))", " ", "« » needs a space outside"),
    R("fa-paren-in", "error", r"(?<=\()[ \t]+(?=\S)|(?<=\S)[ \t]+(?=\))", "", "space inside ( )"),
    R("fa-paren-out", "error", rf"(?<=[{FA}])(?=\([{FA}])|(?<=\))(?=[{FA}])", " ", "( ) needs a space outside"),
    R("fa-quotes", "error", rf"[\"“”]([^\"“”\n]*[{FA}][^\"“”\n]*)[\"“”]", r"«\1»", "Latin quotation marks around Persian text"),
    R("fa-latin-digit", "choice", r"(?<![A-Za-z0-9۰-۹.,/_:=+−^-])(?!(?<![\s\S])[0-9]+\.\s)[0-9]+(?![.,/_=+−^%-]\w|[A-Za-z0-9۰-۹])", None,
      "Latin digits in Persian text: allowed for formulas, otherwise Persian digits"),
    R("fa-decimal", "look", r"(?<![\w.])[۰-۹]+[.,/][۰-۹]+(?![\w.])", None, "decimal is «٫», thousands «٬»; the slash is for dates and fractions; a dot is right only in a section number"),
] + [R("fa-usage", "look", rf"(?<![{FA}{Z}])(?:{k})(?![{FA}{Z}])", None, v) for k, v in FA_WORDS.items()]

EN_RULES = [
    R("en-double-hyphen", "error", r"(?<=[\w”’\"]) ?--(?!-) ?(?=[\w“‘\"])", "—", "two hyphens for a dash"),
    R("en-space-before", "error", r"(?<=\w) +(?=[,;:!?](?:\s|$))|(?<=\w) +(?=\.(?:\s|$))", "", "space before a punctuation mark", re.M),
    R("en-space-after", "error", r"(?<=[a-z][,;])(?=[A-Za-z])", " ", "no space after a punctuation mark"),
    R("en-range", "look", r"(?<![\w-])\d{1,4}-\d{1,4}(?![\w-])", None, "number range takes an en dash; a phone number or code does not"),
    R("en-hyphen-dash", "look", r"(?<=\w) - (?=\w)", None, "hyphen used as a dash: em dash (US) or spaced en dash (UK)"),
    R("en-stock", "look", r"\b(?:delve[sd]?|tapestry|testament to|in today['’]s fast-paced|it['’]s (?:important|worth) (?:to note|noting)|"
      r"a (?:myriad|plethora) of|navigat(?:e|ing) the complexities|game[- ]changer|ever-evolving|nestled in|"
      r"couldn['’]t help but|a breath (?:he|she|they|I) didn['’]t know|sent shivers down)\b", None, "stock phrase", re.I),
    R("en-not-just", "look", r"\b(?:not (?:just|only|merely) [^.;\n]{3,60}?(?:, but|; it['’]s|—it['’]s)|(?:isn|wasn)['’]t (?:just|about) [^.;\n]{3,60}[.;—] ?[Ii]t['’]?s?\b)", None,
      "“not just X but Y” pattern: fine once, a tic when repeated"),
]

US_UK = """color colour|colors colours|favor favour|favorite favourite|honor honour|labor labour|neighbor neighbour|behavior behaviour|
harbor harbour|humor humour|rumor rumour|center centre|theater theatre|meter metre|fiber fibre|gray grey|traveled travelled|
traveling travelling|canceled cancelled|modeling modelling|labeled labelled|jewelry jewellery|catalog catalogue|dialog dialogue|
defense defence|offense offence|fulfill fulfil|skillful skilful|aging ageing|plow plough|skeptical sceptical|pajamas pyjamas|
toward towards|whiskey whisky|mold mould|tire tyre|analyze analyse|paralyze paralyse|gotten got|math maths|mom mum"""
US_UK = [p.split() for p in US_UK.replace("\n", "").split("|")]
NOT_ISE = set("""advertise advise arise chastise circumcise comprise compromise demise despise devise disguise enterprise
excise exercise expertise franchise guise improvise incise merchandise otherwise paradise precise premise promise raise praise
revise rise supervise surmise surprise televise treatise wise likewise noise poise cruise bruise""".split())

OTHER = {
    "ar": [
        R("ar-persian-letter", "error", r"[یکہ]", lambda m: {"ی": "ي", "ک": "ك", "ہ": "ه"}[m.group()],
          "Persian or Urdu code point in Arabic text (final ى and ي still need a reader)"),
        R("ar-latin-mark", "error", rf"(?<=[{FA}»)]) ?([,;?])(?=\s|$)", lambda m: {",": "،", ";": "؛", "?": "؟"}[m.group(1)], "Latin punctuation after Arabic text", re.M),
        R("ar-space-before", "error", rf"(?<=[{FA}»)]) +(?=[،؛:!؟](?:\s|$))", "", "space before a punctuation mark", re.M),
        R("ar-waw", "error", rf"(?<=\s)و +(?=[{FA}])", "و", "conjunction «و» is written against the next word"),
    ],
    "fr": [
        R("fr-high-marks", "error", rf"(?<=[\w)»])[ {NB}]?(?=[;!?](?:\s|$|»|{NB}))", NNB, "thin no-break space before ; ! ?", re.M),
        R("fr-colon", "error", r"(?<=[^\W\d_]) ?(?=:(?:\s|$))", NB, "no-break space before a colon", re.M),
        R("fr-guillemets", "error", r"«[ \t]*(?=\S)|(?<=[^\s\u00a0])[ \t]*»", lambda m: "«" + NB if "«" in m.group() else NB + "»", "no-break space inside « »"),
        R("fr-quotes", "look", r"[\"“][^\"”\n]+[\"”]", None, "French uses « … »; “ … ” only inside them"),
    ],
    "de": [
        R("de-quotes", "error", r"(?:(?<=\s)|(?<=^)|(?<=\())[\"“”]([^\"“”„\n]+)[\"“”]", r"„\1“", "German quotation marks are „ … “ (or » … «)", re.M),
        R("de-space-before", "error", r"(?<=\w) +(?=[,;:!?](?:\s|$))", "", "space before a punctuation mark", re.M),
        R("de-dash", "look", r"(?<=\w) - (?=\w)", None, "hyphen used as a dash: spaced en dash –"),
        R("de-old-spelling", "look", r"\b(?:daß|muß|mußte|läßt|Fluß|Schluß|Prozeß)\b", None, "spelling from before the 1996 reform"),
    ],
    "es": [
        R("es-opening", "error", r"(?:(?<=^)|(?<=[.!?…] )|(?<=— )|(?<=—))(?![¿¡])[^¿¡.!?\n]+[?!]", None, "opening ¿ or ¡ is missing", re.M),
        R("es-space-before", "error", r"(?<=\w) +(?=[,;:!?](?:\s|$))", "", "space before a punctuation mark", re.M),
        R("es-hyphen-dialogue", "look", r"^- ?(?=[¿¡A-ZÁÉÍÓÚÑ])", None, "dialogue opens with a dash (—), without a space", re.M),
    ],
    "tr": [
        R("tr-combining-dot", "error", r"i\u0307", "i", "stray combining dot: made by lower-casing İ with the wrong locale"),
        R("tr-space-before", "error", r"(?<=\w) +(?=[,;:!?](?:\s|$))", "", "space before a punctuation mark", re.M),
        R("tr-de-da", "look", r"\b\w+ (?:te|ta)\b", None, "the conjunction is always “de/da”; “-te/-ta” is a suffix and is joined"),
    ],
    "ru": [
        R("ru-quotes", "error", r"[\"“]([^\"”\n]*[а-яё][^\"”\n]*)[\"”]", r"«\1»", "Russian quotation marks are « … », inside them „ … “"),
        R("ru-hyphen-dash", "error", r"(?<=[\w»)“]) - (?=[\w«(])", NB + "— ", "hyphen used as a dash"),
        R("ru-space-before", "error", r"(?<=\w) +(?=[,;:!?](?:\s|$))", "", "space before a punctuation mark", re.M),
    ],
}

# Persian fixes are ordered: letters first, then joins, then spacing.
LANG_RULES = dict(OTHER, fa=FA_RULES, en=EN_RULES)


def base(lang):
    return (lang or "").lower().replace("_", "-").split("-")[0]


def rules_for(lang):
    rules = COMMON + LANG_RULES.get(base(lang), [])
    if (lang or "").lower().replace("_", "-") == "fr-ca":  # Québec puts no space, or a thin one, before ; ! ?
        rules = [r for r in rules if r.name != "fr-high-marks"]
    return rules


# In right-to-left text, a left-to-right run holding a Latin letter or a mathematical sign is a formula or a
# foreign phrase, marked as such or not. Its commas, digits and spacing are its own.
LTR_RUN = re.compile("[^\u0590-\u08ff\u200c«»\\n\ue000\ue001]+")
LTR_SIGN = re.compile("[A-Za-z\u0370-\u03ff\u2070-\u209f\u2100-\u22ff\u27c0-\u2aff\U0001d400-\U0001d7ff=+<>^±×÷√−{}]")
EDGE = " \t,;?!.:*_|"


def _unmatched(t):
    """Positions of brackets without a partner."""
    stack, lone = [], set()
    for i, ch in enumerate(t):
        if ch in "([":
            stack.append((ch, i))
        elif ch in ")]":
            if stack and stack[-1][0] == {")": "(", "]": "["}[ch]:
                stack.pop()
            else:
                lone.add(i)
    return lone | {i for _, i in stack}


def protect(md, lang=""):
    held = []

    def hold(text):
        held.append(text)
        return _token(len(held) - 1)

    def run(m):
        t = m.group()
        core = t.strip(EDGE)
        # an opening bracket that closes after the run belongs to the sentence, not to the formula
        while core and 0 in _unmatched(core):
            core = core[1:].strip(EDGE)
        while core and len(core) - 1 in _unmatched(core):
            core = core[:-1].strip(EDGE)
        if len(core) < 2 or not LTR_SIGN.search(core):
            return t
        a = t.index(core)
        z = a + len(core)
        odd = lambda: t[a:z].count("**") % 2 or t[a:z].replace("**", "").count("*") % 2
        while odd() and t[z:z + 1] == "*":  # keep both halves of an emphasis mark on the same side
            z += 1
        while odd() and a and t[a - 1] == "*":
            a -= 1
        return t[:a] + hold(t[a:z]) + t[z:]

    text = PROTECT.sub(lambda m: hold(m.group()), md)
    if base(lang) in ("fa", "ar", "ur", "ckb", "he"):
        lines = text.split("\n")
        for i, line in enumerate(lines):
            cells = line.split("|") if line.lstrip().startswith("|") else [line]
            lines[i] = "|".join(LTR_RUN.sub(run, c) for c in cells)
        text = "\n".join(lines)
    return text, held


def restore(md, held):
    while HELD.search(md):  # a held formula can itself hold a note marker
        md = HELD.sub(lambda m: held[_index(m.group(1))], md)
    return md


def _is_table_or_box(line):
    return line.lstrip().startswith(("|", ":::"))


def fix(md, lang, digits=False):
    """Apply every automatic correction. Returns (new_text, Counter of rule names)."""
    text, held = protect(md, lang)
    counts = collections.Counter()
    for _ in range(3):  # one correction can expose another
        before = text
        lines = text.split("\n")
        for rule in rules_for(lang):
            if rule.fix is None:
                continue
            for i, line in enumerate(lines):
                if rule.name == "double-space" and _is_table_or_box(line):
                    continue
                lines[i], n = rule.pattern.subn(rule.fix, line)
                if lines[i] != line:
                    counts[rule.name] += n
        if digits and base(lang) == "fa":
            pat = next(r.pattern for r in FA_RULES if r.name == "fa-latin-digit")
            for i, line in enumerate(lines):
                if re.search(f"[{FA}]", line):
                    lines[i], n = pat.subn(lambda m: "".join(chr(ord(c) - 48 + 0x06F0) for c in m.group()), line)
                    counts["fa-latin-digit"] += n
        text = "\n".join(lines)
        if text == before:
            break
    return restore(text, held), +counts


def _line_of(starts, pos):
    import bisect
    return bisect.bisect_right(starts, pos)


def check(md, lang):
    """Return a list of findings: dict(line, rule, severity, text, message, fixable)."""
    text, held = protect(md, lang)
    out = []

    def unmask(s):
        s = HELD.sub(lambda m: held[_index(m.group(1))] if len(held[_index(m.group(1))]) < 40 else "…", s)
        return re.sub("[\ue000-\ue019]+", "…", s)
    # Line numbers must follow the original even when a held block spans lines.
    offset, line_map = 0, []
    for line in text.split("\n"):
        line_map.append(offset + 1)
        offset += 1 + sum(held[_index(i)].count("\n") for i in HELD.findall(line))
    for n, line in enumerate(text.split("\n")):
        for rule in rules_for(lang):
            if rule.name == "double-space" and _is_table_or_box(line):
                continue
            if rule.name == "fa-latin-digit" and not re.search(f"[{FA}]", line):
                continue
            for m in rule.pattern.finditer(line):
                a, b = max(0, m.start() - 22), min(len(line), m.end() + 22)
                out.append(dict(line=line_map[n], rule=rule.name, severity=rule.severity, text=unmask(line[a:b]).strip(),
                                message=rule.message, fixable=rule.fix is not None))
    out += open_questions(md) + structure(md)
    out += consistency(restore(HELD.sub(" ", text), held), lang)
    return out


def _f(line, rule, severity, text, message):
    return dict(line=line, rule=rule, severity=severity, text=text, message=message, fixable=False)


ORDINALS = {w: i for i, ws in enumerate([
    (), ("اول", "یکم", "نخست", "one", "first"), ("دوم", "two", "second"), ("سوم", "three", "third"), ("چهارم", "four", "fourth"),
    ("پنجم", "five", "fifth"), ("ششم", "six", "sixth"), ("هفتم", "seven", "seventh"), ("هشتم", "eight", "eighth"),
    ("نهم", "nine", "ninth"), ("دهم", "ten", "tenth"), ("یازدهم", "eleven", "eleventh"), ("دوازدهم", "twelve", "twelfth")]) for w in ws}
CHAPTER = re.compile(r"^(?:فصل|بخش|chapter|part|kapitel|chapitre|cap[ií]tulo|глава|bölüm|الفصل)\s+([\w۰-۹]+)", re.I)


def _paired(t, o, c):
    depth = 0
    for i, ch in enumerate(t):
        if ch == o:
            depth += 1
        elif ch == c:
            if depth:
                depth -= 1
            elif not (o == "(" and re.search(r"(?:^|[\s؛.،:])(?:الف|\wـ?|\d{1,2})$", t[:i])):  # «الف)» or "1)" opens an item
                return False
    return depth == 0


def open_questions(md):
    blank = CODE.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), md)
    return [_f(blank.count("\n", 0, m.start()) + 1, "placeholder", "error", " ".join(m.group().split())[:160],
               "unresolved placeholder: ask the author, do not guess") for p in (OPEN, STUB) for m in p.finditer(blank)]


def structure(md):
    from textio import FA_DIGITS, blocks, plain
    out, level, chapters, seen = [], 0, [], {}
    refs = collections.Counter(re.findall(r"\[\^([^\]]+)\](?!:)", md))
    defs = collections.Counter(re.findall(r"(?m)^\[\^([^\]]+)\]:", md))
    for k in refs:
        if k not in defs:
            out.append(_f(0, "note-missing", "error", f"[^{k}]", "note marker without a note"))
    for k in defs:
        if k not in refs:
            out.append(_f(0, "note-orphan", "error", f"[^{k}]", "note without a marker in the text"))
    in_code = False
    for n, b in blocks(md):
        if b.count("```") % 2:
            in_code = not in_code
        if in_code or b.startswith("```"):
            continue
        m = re.match(r"(#{1,6})\s+(.*)", b)
        if m:
            now = len(m.group(1))
            if level and now > level + 1:
                out.append(_f(n, "heading-skip", "error", m.group(2)[:60], f"heading level jumps from {level} to {now}"))
            level = now
            c = CHAPTER.match(plain(m.group(2)))
            if c and now == 1:
                w = c.group(1).translate(FA_DIGITS).lower()
                num = int(w) if w.isdigit() else ORDINALS.get(w)
                if num:
                    chapters.append((n, num, m.group(2)))
            continue
        t = plain(b)
        if len(t) > 60 and not b.lstrip().startswith("|"):
            if t in seen:
                out.append(_f(n, "duplicate-paragraph", "error", t[:60], f"same paragraph as line {seen[t]}"))
            seen.setdefault(t, n)
        for o, c in ("()", "[]", "«»", "“”", "„“"):
            if o == "„" and "„" not in t or o == "“" and "„" in t:
                continue
            if not _paired(t, o, c):
                out.append(_f(n, "unbalanced", "error", t[:60], f"{o} and {c} do not pair in this paragraph"))
        for s in re.split(r"(?<=[.!؟?])\s", t):
            k = len(words(s))
            if k > 60 and not b.lstrip().startswith("|"):
                out.append(_f(n, "long-sentence", "look", s[:60], f"sentence of {k} words"))
    for (_, a, _), (n, b, t) in zip(chapters, chapters[1:]):
        if b not in (a + 1, 1):
            out.append(_f(n, "chapter-number", "error", t[:60], f"chapter {b} follows chapter {a}"))
    return out


HAMZA = {"مسأله": "مسئله", "مساله": "مسئله", "هیأت": "هیئت", "جرأت": "جرئت", "نشأت": "نشئت"}  # one word, two seats for hamza


def _key(w):
    for a, b in HAMZA.items():
        w = w.replace(a, b)
    w = w.lower().replace("هٔ", "هی").replace("ۀ", "هی").replace(Z, "").replace("-", "").replace("\u0654", "").replace("’", "'")
    return w.translate(str.maketrans({"ئ": "ی", "ي": "ی", "ك": "ک", "أ": "ا", "إ": "ا", "ۀ": "ه", "ؤ": "و", "ة": "ت"}))


def consistency(text, lang):
    """Forms that are each acceptable but should not be mixed in one book."""
    lang_full, lang = (lang or "").lower(), base(lang)
    out = []

    def mixed(rule, forms, message):
        forms = {k: v for k, v in forms.items() if v}
        if len(forms) > 1:
            out.append(_f(0, rule, "choice", " | ".join(f"{k} ×{v}" for k, v in sorted(forms.items(), key=lambda x: -x[1])), message))

    count = lambda p, fl=0: len(re.findall(p, text, fl))
    mixed("ellipsis", {"…": text.count("…"), "...": count(r"(?<!\.)\.\.\.(?!\.)")}, "two forms of ellipsis")
    # a half-space after a letter that never joins is invisible in print, so it is not a second spelling
    toks = collections.Counter(re.sub(f"(?<=[اآدذرزژو]){Z}", "", w) for w in words(text) if not w.isdigit())
    groups = collections.defaultdict(dict)
    for w, n in toks.items():
        if len(w) > 3:
            groups[_key(w)][w.lower() if lang != "de" else w] = groups[_key(w)].get(w.lower() if lang != "de" else w, 0) + n
    joints = lambda w: {len(w[:i].replace(Z, "")) for i, ch in enumerate(w) if ch == Z}
    for forms in groups.values():
        a = sorted((joints(w) for w in forms), key=len)
        if all(x <= y for x, y in zip(a, a[1:])) and len(forms) > 1:  # «رابطه‌ای» and «رابط‌های» are two words
            mixed("spelling-variant", forms, "one word, more than one spelling")
    if lang == "fa":
        mixed("fa-ezafe-he", {"هٔ/ۀ": count("ه\u0654|ۀ"), "ه‌ی": count(rf"ه{Z}ی(?![{FA}{Z}])")}, "two ways to write ezafe after silent he")
        mixed("fa-quote", {"« »": text.count("«"), "“ ”": text.count("“")}, "two kinds of quotation mark")
    if lang == "en":
        ise = collections.Counter()
        for w, n in toks.items():
            m = re.fullmatch(r"([a-z]{3,}?)(i[sz])(e|es|ed|ing|ation|ations)", w.lower())
            if m and m.group(1) + "ise" not in NOT_ISE:
                ise["-" + m.group(2) + "e"] += n
        mixed("en-ize-ise", ise, "Oxford spelling takes -ize with British spelling; other British houses take -ise")
        low = collections.Counter()
        for w, n in toks.items():
            low[w.lower()] += n
        us = {a: low[a] for a, b in US_UK if low[a] and a not in ("got", "tire", "meter", "mold")}
        uk = {b: low[b] for a, b in US_UK if low[b] and b not in ("got",)}
        if us and uk:
            top = lambda d: ", ".join(sorted(d, key=lambda k: -d[k])[:6])
            out.append(_f(0, "en-variety", "choice", f"US: {top(us)} | UK: {top(uk)}", "American and British spelling mixed"))
        elif (us and lang_full in ("en-gb", "en-au", "en-nz")) or (uk and lang_full == "en-us"):
            d = us or uk
            out.append(_f(0, "en-variety", "choice", ", ".join(list(d)[:8]), f"does not match {lang_full}"))
        mixed("en-quotes", {"curly": count("[“”‘’]"), "straight": count("[\"']")}, "straight and curly quotation marks")
        mixed("en-serial-comma", {"a, b, and c": count(r"\w+, [\w ]{2,20}, (?:and|or) \w"), "a, b and c": count(r"\w+, \w+ (?:and|or) \w+")},
              "serial comma used in some lists only (rough count)")
        mixed("en-dash-style", {"closed em —": count(r"\w—\w"), "spaced en –": count(r"\w – \w"), "spaced em —": count(r"\w — \w")}, "more than one kind of dash")
        n = len(words(text))
        em = text.count("—")
        if n > 500 and em * 1000 / n > 8:
            out.append(_f(0, "en-dash-density", "look", f"{em} in {n} words", "many em dashes: vary the sentences"))
    return out
