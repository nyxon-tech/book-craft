"""python3 -m unittest discover -s tests   (needs only Python; the PDF test needs Chrome or Edge)"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "book-craft", "scripts")
sys.path.insert(0, SCRIPTS)
sys.dont_write_bytecode = True
import build  # noqa: E402
import compare  # noqa: E402
import lint  # noqa: E402
import textio  # noqa: E402

fa = lambda t, **k: lint.fix(t, "fa", **k)[0]
Z = "\u200c"


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()



def rules(t, lang):
    return {f["rule"] for f in lint.check(t, lang)}


class Persian(unittest.TestCase):
    def test_joins(self):
        self.assertEqual(fa("می رود و نمی خواهد"), f"می{Z}رود و نمی{Z}خواهد")
        self.assertEqual(fa("کتاب ها و خانه هایشان"), f"کتاب{Z}ها و خانه{Z}هایشان")
        self.assertEqual(fa("کار ها"), "کارها")  # nothing after a letter that never joins
        self.assertEqual(fa("بزرگ ترین"), f"بزرگ{Z}ترین")
        self.assertEqual(fa("خانه ی ما"), f"خانه{Z}ی ما")
        self.assertEqual(fa("کتاب ها ی علمی را نوشته اند"), f"کتاب{Z}های علمی را نوشته{Z}اند")

    def test_glued_and_missing_letters(self):
        self.assertEqual(fa("نمیکرد و میرسد و میگفت"), f"نمی{Z}کرد و می{Z}رسد و می{Z}گفت")
        self.assertEqual(fa("ساخته می شده است"), f"ساخته می{Z}شده است")
        self.assertEqual(fa("مثلا چلچله ئی"), f"مثلاً چلچله{Z}ای")
        self.assertIn("fa-usage", rules("بنام خدا", "fa"))

    def test_wine_is_not_a_prefix(self):
        for t in ("می ناب نوشید", "می و معشوق", "گر می فروش حاجت رندان روا کند", "می خورده و مست",
                  "میز و میدان و میوه و میهن و میراث و میرزا و میان", "پژوهش میدانی", "پیش از آنکه بمیرد و نمیرد", "کلاه و اصلاح و اولاد"):
            self.assertEqual(fa(t), t)

    def test_punctuation(self):
        self.assertEqual(fa('سلام ,خوبی ? گفت "بیا" .'), "سلام، خوبی؟ گفت «بیا».")
        self.assertEqual(fa("آمد.رفت و ه.ش و ۱۲:۳۰"), "آمد. رفت و ه.ش و ۱۲:۳۰")
        self.assertEqual(fa("از «اگر»ها"), "از «اگر»ها")

    def test_code_points(self):
        self.assertEqual(fa("كتاب يك ٣ سـلام هـ"), "کتاب یک ۳ سلام هـ")

    def test_formulas_links_and_arabic_are_untouched(self):
        for t in ("A = {1, 2, 3} است", "در (0,1) و p(x, y) باشد", "https://a.ir/b?c=1,2 را ببینید", "`می رود`", "$x , y$",
                  "::: arabic\nيا أيها الناس كلوا\n:::"):
            self.assertEqual(fa(t, digits=True), t)

    def test_digits(self):
        self.assertEqual(fa("سال 1402 و فصل 3، تلفن 021-1234، نسخهٔ 2.5", digits=True), "سال ۱۴۰۲ و فصل ۳، تلفن 021-1234، نسخهٔ 2.5")

    def test_list_numbers_are_markup(self):
        self.assertEqual(fa("1. یک\n2. دو در سال 1402. بعد", digits=True), "1. یک\n2. دو در سال ۱۴۰۲. بعد")
        self.assertNotIn("fa-latin-digit", rules("1. یک\n2. دو", "fa"))

    def test_variants_and_not_lookalikes(self):
        self.assertIn("spelling-variant", rules("مسئله و باز مسأله", "fa"))
        self.assertIn("spelling-variant", rules(f"کتابخانه و باز کتاب{Z}خانه", "fa"))
        self.assertNotIn("spelling-variant", rules(f"رابطه{Z}ای با رابط{Z}های دیگر", "fa"))

    def test_list_marker_is_not_an_unbalanced_bracket(self):
        self.assertNotIn("unbalanced", rules("الف) یک مورد (خوب) است؛ ب) دو", "fa"))
        self.assertIn("unbalanced", rules("یک مورد (خوب است", "fa"))


class Everyone(unittest.TestCase):
    def test_idempotent_and_same_words(self):
        for path, lang in (("examples/fa-tea/raw.md", "fa"), ("examples/en-tide/raw.md", "en-GB")):
            raw = read(path)
            once = lint.fix(raw, lang, digits=True)[0]
            self.assertEqual(lint.fix(once, lang, digits=True)[0], once)
            g = compare.guard(raw, once, lang)
            self.assertEqual((g["missing"], g["paragraphs_missing"], g["stats"]["unchanged"]), ([], [], 1.0))

    def test_edited_samples_are_clean(self):
        for path, lang in (("examples/fa-tea/edited.md", "fa"), ("examples/en-tide/edited.md", "en-GB")):
            self.assertEqual(lint.check(read(path), lang), [])

    def test_structure(self):
        self.assertTrue({"heading-skip", "chapter-number", "note-missing", "note-orphan", "placeholder"} <=
                        rules("# Chapter One\n\ntext[^1]\n\n### Deep\n\n# Chapter Three\n\n[? ask]\n\n[^9]: lost", "en"))

    def test_no_open_question_hides(self):
        long = "[؟ " + "خیلی " * 40 + "؟]"
        for t in (long, "[؟ which book is meant?]", "[؟ یک\nدو]", "::: arabic\nمتن [؟]\n:::", "در $x [? y] $ است", "این TODO است"):
            self.assertIn("placeholder", rules(t, "fa"), t)
        self.assertNotIn("placeholder", rules("`[?]` and [a link](https://a.ir/TODO)", "en"))

    def test_line_numbers_survive_held_blocks(self):
        t = "a\n\n::: raw\nx\ny\n:::\n\nTODO here"
        self.assertEqual([f["line"] for f in lint.check(t, "en") if f["rule"] == "placeholder"], [8])

    def test_english(self):
        self.assertIn("en-variety", rules("The colour of the center.", "en-GB"))
        self.assertIn("en-ize-ise", rules("We organize and realise it.", "en-GB"))
        self.assertNotIn("en-ize-ise", rules("We organize and advertise with exercise.", "en-GB"))
        self.assertEqual(lint.fix("He left -- alone , then", "en")[0], "He left—alone, then")

    def test_other_languages(self):
        n, t = "\u00a0", "\u202f"
        f = lambda x, lang: lint.fix(x, lang)[0]
        self.assertEqual(f("Vraiment ? « Oui » dit-il : non !", "fr"), f"Vraiment{t}? «{n}Oui{n}» dit-il{n}: non{t}!")
        self.assertEqual(f("Vraiment?", "fr-CA"), "Vraiment?")
        self.assertEqual(f('Er sagte "Ja" .', "de"), "Er sagte „Ja“ .")
        self.assertEqual(f('Он сказал "да" - и ушёл', "ru"), f"Он сказал «да»{n}— и ушёл")
        self.assertEqual(f("یک کتاب, و کتاب", "ar"), "يك كتاب، وكتاب")
        self.assertIn("es-opening", rules("Qué hora es?", "es"))
        self.assertNotIn("es-opening", rules("¿Qué hora es?", "es"))
        self.assertIn("tr-combining-dot", rules("i\u0307stanbul", "tr"))
        for x, lang in (("Vraiment ? « Oui »", "fr"), ('"Ja" und "Nein"', "de"), ('"да" - нет', "ru")):
            self.assertEqual(f(f(x, lang), lang), f(x, lang))


class Guard(unittest.TestCase):
    def test_losses_are_found(self):
        a = "In 1968 there were 41 boats, said Alec Reid.[^1]\n\nA second paragraph about the harbour wall and its keeper.\n\n[^1]: Log."
        g = compare.guard(a, "In 1986 there were many boats, said Alec.", "en")
        lost = {(k, v) for k, v, _ in g["missing"]}
        self.assertTrue({("number", "1968"), ("number", "41"), ("name", "Reid"), ("note", "[^1]")} <= lost)
        self.assertEqual(len(g["paragraphs_missing"]), 2)
        self.assertIn(("number", "1986", 1), g["new"])

    def test_expanded_paragraph_is_not_a_loss(self):
        g = compare.guard("گزاره جمله‌ای خبری است که درست یا نادرست است.", "گزاره جمله‌ای خبری است که یا درست یا نادرست است؛ مثلاً «برف سفید است» گزاره است.", "fa")
        self.assertEqual(g["paragraphs_missing"], [])

    def test_questions_are_not_prose_and_cuts_are_listed(self):
        a = "# پیش گفتار\n\nلازم به ذکر است که من بیست و هشت سال نجار بودم و این را برای شاگردهایم نوشتم."
        g = compare.guard(a, "# پیشگفتار\n\nمن بیست و هشت سال نجار بودم و این را برای شاگردهایم نوشتم. [؟ سال ۱۳۹۰ یا ۱۳۹۱؟]", "fa")
        self.assertEqual((g["paragraphs_missing"], g["paragraphs_new"]), ([], []))
        self.assertEqual([k for k, *_ in g["new"]], ["open question"])
        self.assertEqual(g["stats"]["voice"]["after"]["questions_per_1000"], 0)
        self.assertEqual(g["reworded"], [(3, "لازم به ذکر است که", "")])

    def test_learn(self):
        d = compare.learn(read("examples/fa-tea/raw.md"), read("examples/fa-tea/edited.md"), "fa")
        self.assertEqual(d["findings"]["fa-mi"][1], 0)
        self.assertGreater(d["findings"]["fa-mi"][0], 10)


class Files(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def path(self, n):
        return os.path.join(self.tmp.name, n)

    def test_half_space_typed_as_a_direction_mark(self):
        self.assertEqual(textio.clean_marks("می\u200fرود \u200eA\u200e"), f"می{Z}رود A")

    def docx(self, name, lang):
        cfg = build.load_config(os.path.join(ROOT, "examples", name, "book.json"))
        sections, notes = build.parse(read("examples", name, "edited.md"))
        out = self.path("b.docx")
        build.Docx(cfg, notes, os.path.join(ROOT, "examples", name)).build(sections, out)
        return out

    def test_word_file_round_trip(self):
        for name, lang in (("fa-tea", "fa"), ("en-tide", "en-GB")):
            out = self.docx(name, lang)
            with zipfile.ZipFile(out) as z:
                for n in z.namelist():
                    if n.endswith((".xml", ".rels")):
                        xml.dom.minidom.parseString(z.read(n))
            back, _ = textio.read(out, self.path("media-" + name))
            g = compare.guard(read("examples", name, "edited.md"), back, lang)
            self.assertEqual([m for m in g["missing"] if m[0] not in ("note", "formula", "image")], [], name)
            self.assertRegex(back, r"!\[[^\]]*\]\([^)]+\.png\)")
            self.assertEqual([t for _, t in g["paragraphs_missing"]], [], name)

    def test_superscripts_survive_word(self):
        p = build.Docx(dict(lang="fa", dir="rtl", size=(145, 215), title="t", author="a", words=build.WORDS["fa"], contents=False), {}, ROOT)
        out = self.path("s.docx")
        p.build(build.parse("# فصل\n\nجدول 2^{n×m} سطر و a_{1} دارد.")[0], out)
        self.assertIn("2^{n×m}", textio.read(out)[0])
        self.assertIn("a_{1}", textio.read(out)[0])

    def test_formula_stays_whole(self):
        for t in ("پس (*a*, *b*) = {{*a*}, {*a*, *b*}} است", "∼(*p* ∧ *q*) ≡ ∼*p* ∨ ∼*q*", "(A ∪ B)′ = A′ (در مجموعه‌ها)"):
            ltr = [r[1] for r in build.inline(t, True) if r[0] == "ltr"]
            self.assertEqual(len(ltr), 1, t)
            self.assertNotIn("*", ltr[0])
            self.assertEqual(ltr[0].count("("), ltr[0].count(")"))

    def test_bars_are_not_a_table_and_numbers_go_on(self):
        s, _ = build.parse("# x\n\n|A| = |B| است\n\n1. a\n\n2. b\n\n3. c\n\nz\n\n7. d")
        self.assertEqual([b[0] for b in s[0]["blocks"]], ["p", "list", "p", "list"])
        self.assertEqual((len(s[0]["blocks"][1][2]), s[0]["blocks"][3][1]), (3, 7))

    def test_errors_are_explained(self):
        with open(self.path("b.json"), "w") as f:
            json.dump(dict(title="t", author="a", lang="en", isbn="1"), f)
        with self.assertRaisesRegex(build.BuildError, "isbn"):
            build.load_config(self.path("b.json"))
        with self.assertRaisesRegex(build.BuildError, "never closed"):
            build.parse("# a\n\n::: box\nx")
        with open(self.path("x.docx"), "w") as f:
            f.write("not a zip")
        with self.assertRaisesRegex(textio.ManuscriptError, "not a valid"):
            textio.read(self.path("x.docx"))

    def test_command_line_never_overwrites(self):
        cli = lambda *a: subprocess.run([sys.executable, os.path.join(SCRIPTS, "book.py"), *a], capture_output=True, text=True, encoding="utf-8", timeout=60)
        src = os.path.join(ROOT, "examples/fa-tea/raw.md")
        self.assertEqual(cli("fix", src, "--lang", "fa", "-o", self.path("o.md")).returncode, 0)
        self.assertIn("exists", cli("fix", src, "--lang", "fa", "-o", self.path("o.md")).stderr)
        self.assertIn("never writes over", cli("fix", src, "--lang", "fa", "--force", "-o", src).stderr)
        self.assertEqual(cli("check", src, "--lang", "fa").returncode, 1)
        r = cli("build", src, os.path.join(ROOT, "examples/fa-tea/book.json"), "-o", self.path("out"))
        self.assertIn("not ready to print", r.stderr)

    def test_pdf(self):
        try:
            build.find_chrome()
        except build.BuildError:
            self.skipTest("no Chrome or Edge")
        cfg = build.load_config(os.path.join(ROOT, "examples/fa-tea/book.json"))
        sections, notes = build.parse(read("examples/fa-tea/edited.md"))
        info = build.build_pdf(cfg, sections, notes, os.path.join(ROOT, "examples/fa-tea"), self.path("b.pdf"))
        pages, dests = build.read_pdf(self.path("b.pdf"))
        self.assertEqual(pages, info["pages"])
        for n in range(len(sections)):
            self.assertEqual(dests[f"s-{n}"] % 2, 1, "chapters open on a recto page")
        self.assertEqual(info["toc"]["c1"], "۱")
        with open(self.path("b.pdf"), "rb") as f:
            box = re.search(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]", f.read())
        self.assertAlmostEqual(float(box.group(1)) / 72 * 25.4, 145, delta=0.6)


if __name__ == "__main__":
    unittest.main()
