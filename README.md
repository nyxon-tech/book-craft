<p align="center">
  <img src="./assets/readme/hero.webp" width="100%" alt="book-craft: two finished pages of a book; then the typed manuscript of the same book is marked with a red pen and corrected">
</p>

<h1 align="center">book-craft</h1>

<p align="center">
  Give it your raw manuscript. Get back an edited book,<br>
  a list of every change that matters, and pages ready for the printer.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-1.0.0-d2202f?style=flat-square&labelColor=16181d" alt="Version 1.0.0">
  <img src="https://img.shields.io/badge/English%20%C2%B7%20%D9%81%D8%A7%D8%B1%D8%B3%DB%8C%20%C2%B7%20more-d2202f?style=flat-square&labelColor=16181d" alt="English, Persian and other languages">
  <img src="https://img.shields.io/badge/Claude%20Code%20%C2%B7%20any%20agent-d2202f?style=flat-square&labelColor=16181d" alt="Claude Code and any other agent">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-d2202f?style=flat-square&labelColor=16181d" alt="MIT license"></a>
</p>

<p align="center">
  <b>English</b> &nbsp;·&nbsp; <a href="./README.fa.md">فارسی</a>
</p>

<p align="center">
  <a href="#before">Before and after</a> &nbsp;·&nbsp;
  <a href="#pages">Pages</a> &nbsp;·&nbsp;
  <a href="#install">Install</a> &nbsp;·&nbsp;
  <a href="#start">First book</a> &nbsp;·&nbsp;
  <a href="#learn">Learning</a> &nbsp;·&nbsp;
  <a href="#rules">Country rules</a> &nbsp;·&nbsp;
  <a href="#guard">Guard</a>
</p>

A skill that lets your AI agent work like a book editor. It looks up today's publishing rules in the book's own country before it edits. It keeps the author's voice, gives a reason for every change of meaning, and asks the author about anything it does not know.

<a id="before"></a>
<h2><img src="./assets/readme/head-1.svg" width="100%" alt="1. Before and after"></h2>

<p align="center">
  <img src="./assets/readme/marks.svg" width="100%" alt="The same lines as typed and as edited. A red pen marks two hyphens, a filler phrase, a stock phrase, a doubled word, American spelling and a stray space">
</p>

A sentence that works stays as it is. Read the whole sample: [raw](./examples/en-tide/raw.md) and [edited](./examples/en-tide/edited.md). The [Persian sample](./examples/fa-tea/edited.md) also has its [list of changes](./examples/fa-tea/changes.md).

<a id="pages"></a>
<h2><img src="./assets/readme/head-2.svg" width="100%" alt="2. Real pages"></h2>

<p align="center">
  <img src="./assets/readme/pages.webp" width="100%" alt="Six pages of the sample book: title, contents, chapter one with a drawn map of the harbour, a text page, chapter two with a note, and chapter three with a table">
</p>

The skill made these pages. The [PDF](./examples/en-tide/book.pdf) and the [Word file](./examples/en-tide/book.docx) are in the repository. We wrote the text and drew the map for the sample.

- Every chapter opens on a right-hand page, and the contents list finds its own numbers.
- Roman numerals in front, arabic from chapter one. In a Persian book, letters in front and Persian digits after.
- The margin at the spine is wider, and grows with the number of pages.
- Right-to-left books are bound, numbered and set the right way round, formulas included.

<a id="install"></a>
<h2><img src="./assets/readme/head-3.svg" width="100%" alt="3. Install"></h2>

In **Claude Code**, send these two lines one after the other:

```text
/plugin marketplace add nyxon-tech/book-craft
/plugin install book-craft@nyxon-book
```

In any other agent that reads skills:

```bash
npx skills add nyxon-tech/book-craft
```

Or copy `skills/book-craft` into your agent's skills folder, for example `~/.claude/skills/book-craft`. Then start a new session.

You need Python 3.9 or newer, and Chrome or Edge for the PDF. Nothing else is installed, and there is no API key.

<a id="start"></a>
<h2><img src="./assets/readme/head-4.svg" width="100%" alt="4. Your first book"></h2>

Hand over the Word file and write something like this:

> Copyedit and line edit this memoir for publication in the UK, 5.5 × 8.5 inches. I am publishing it myself. The readers are adults who know nothing about fishing.

<p align="center">
  <img src="./assets/readme/flow.svg" width="100%" alt="Six steps: research, mechanics, a sample for your approval, edit, guard and layout. If the guard finds something gone, the text goes back to editing. What cannot be read or checked becomes a question for the author">
</p>

At the end you have:

| File | What it is |
| --- | --- |
| Edited manuscript | the book; your own file is never touched |
| Changes | every change of meaning: before, after, why |
| Questions | what only the author knows, most important first |
| Style sheet | the choices made for this book, ready for the next one |
| PDF and Word | pages for the printer, and a file for a publisher |

While a question is still open in the text, the final version is not built.

<a id="learn"></a>
<h2><img src="./assets/readme/head-5.svg" width="100%" alt="5. Learning from your book"></h2>

Do you have a book whose edit you were happy with? Give both the raw and the final version. The skill measures what changed, turns it into rules, shows them to you, and edits the next book the same way.

<p align="center">
  <img src="./assets/readme/learn.svg" width="100%" alt="A raw book of 507 paragraphs beside its approved version of 605, one bar per paragraph: 247 kept word for word, 235 edited, 123 new">
</p>

This was measured on a real textbook. Each bar is one paragraph; the colours show how many, not where. Nearly half the paragraphs were left alone, and most of the growth was definitions, reasons and examples. If you have no such pair, the skill starts textbooks from [this pattern](./skills/book-craft/references/approved-pattern.md).

<a id="rules"></a>
<h2><img src="./assets/readme/head-6.svg" width="100%" alt="6. Each country, its own rules"></h2>

<p align="center">
  <img src="./assets/readme/quotes.svg" width="100%" alt="The word book inside the quotation marks of twelve languages and countries: Persian, US and UK English, Arabic, German, French, Spanish, Russian, Turkish, Japanese, and Chinese in China and Taiwan">
</p>

Quotation marks are only the visible part. Spelling, dashes, digits, dialogue and the order of the first pages differ too, and they change. So the skill looks up the current rule first and writes down its source and how sure it is.

| Language | What is ready |
| --- | --- |
| [English](./skills/book-craft/references/english.md) | full profile, US and UK, with the changes in Chicago's 18th edition |
| [Persian](./skills/book-craft/references/persian.md) | full profile, based on the second edition of the Academy's orthography |
| [Arabic, Turkish, German, French, Spanish, Russian](./skills/book-craft/references/languages.md) | a starting profile and automatic checks |
| Any other | [how to find the rules](./skills/book-craft/references/research.md), and the general checks |

<p align="center">
  <img src="./assets/readme/trims.svg" width="100%" alt="Six page sizes drawn to one scale: 5 by 8, A5, 5.5 by 8.5, 6 by 9, 7 by 10 and 8.5 by 11 inches">
</p>

These and the Persian sizes are built in, and any other size can be given in millimetres.

<a id="guard"></a>
<h2><img src="./assets/readme/head-7.svg" width="100%" alt="7. Nothing goes missing"></h2>

<p align="center">
  <img src="./assets/readme/guard.svg" width="100%" alt="The report of the guard on the English sample: words, words per sentence and first person before and after; one open question missing; three phrases reworded; no paragraph lost">
</p>

An agent that rewrites a text can change a number or drop a paragraph without saying so. Here a script compares the two versions after every stage: numbers, names, quotations, notes, formulas and paragraphs. It also measures sentence length and how often the author says "I", to show whether the voice has moved. The picture is the real report on the sample book.

## Limits

- It is an editor's assistant. Have a person proofread the book, and order a printed proof.
- It does not guarantee facts, clear permissions, or obtain an ISBN or a permit. It reminds you of them.
- In the PDF, notes are at the end of each chapter. In the Word file they are real footnotes.
- The interior is black and white, without bleed, and the PDF is not PDF/X. There is no cover, index or EPUB.
- For a book full of fractions and matrices, set the pages in Word or LaTeX.
- The Word file has not been tested in Microsoft Word.
- The checks for other languages have been tried on single sentences only, not on a book.

What was tested, and how: [docs/TESTING.md](./docs/TESTING.md).

## Questions

<details>
<summary><b>Is my manuscript sent anywhere?</b></summary>

The scripts run on your computer and send nothing. Your agent does read the text, under the terms of the model you use. The skill tells it not to put manuscript text into web searches or public places.
</details>

<details>
<summary><b>Does it write the book for me?</b></summary>

No, it edits. It rewrites only with your clear agreement, and every sentence the agent wrote itself is marked in the list of changes. Some publishers and Amazon KDP ask about that.
</details>

<details>
<summary><b>Is it any use for a novel?</b></summary>

Yes, under different rules: it adds no explanations and does not correct a character's way of speaking. We have not tried it on a whole novel yet.
</details>

## Credits

The source of each rule is in the [reference file](./skills/book-craft/references) for that language. Ideas came from [haowjy/creative-writing-skills](https://github.com/haowjy/creative-writing-skills), modootoday's book-style-sheet-copyedit and [mcoville/Novel-Editing-Automation](https://github.com/mcoville/Novel-Editing-Automation). No code or text was copied from them.

[MIT License](./LICENSE). The Vazirmatn font is under the [SIL Open Font License](./skills/book-craft/assets/fonts/OFL.txt). The pictures on this page are drawn by [this code](./assets/readme/source).

If it helps with your book, a star helps others find it.

<p align="center">
  <a href="https://github.com/nyxon-tech"><img src="./assets/readme/made-by-nyxon.svg" width="220" alt="Made by Nyxon"></a>
  &nbsp;
  <a href="https://github.com/Emadhabibnia1385"><img src="./assets/readme/powered-by-emad.svg" width="220" alt="Powered by Emad Habibnia"></a>
</p>
