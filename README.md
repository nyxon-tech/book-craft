<p align="center">
  <img src="./assets/readme/hero.png" width="100%" alt="book-craft: a raw Persian paragraph with its faults marked, the edited paragraph, and two finished pages of the sample book with a heading, a boxed note, a table, a formula and a couplet.">
</p>

<p align="center"><b>English</b> · <a href="./README.fa.md">فارسی</a></p>

# book-craft

**An agent skill that edits a book and prepares its pages for print.** You give the manuscript and the country it will be published in. The agent looks up the current rules there, edits without taking over the author's voice, and makes:

- the edited manuscript
- a list of every change of meaning, with the reason
- questions for the author, where something could not be read or checked
- a style sheet, so the next book in the series follows the same choices
- a PDF at trim size and a Word file for the publisher

It has full profiles for **Persian** and **English**, starting profiles for Arabic, Turkish, German, French, Spanish and Russian, short notes on others, and a method for a language it has no profile for.

If you have a book **before and after an edit you were happy with**, give it both. It measures what changed, turns that into rules, shows them to you, and edits the next book the same way.

See the samples: Persian [raw](./examples/fa-tea/raw.md) → [edited](./examples/fa-tea/edited.md) → [PDF](./examples/fa-tea/book.pdf), English [raw](./examples/en-tide/raw.md) → [edited](./examples/en-tide/edited.md) → [PDF](./examples/en-tide/book.pdf). Both texts were written for this repository.

## Install

**Claude Code**, as a plugin:

```text
/plugin marketplace add nyxon-tech/book-craft
/plugin install book-craft@nyxon-book
```

**Any agent that reads Agent Skills**, with the [`skills`](https://github.com/vercel-labs/skills) CLI:

```bash
npx skills add nyxon-tech/book-craft
```

**By hand**: copy `skills/book-craft` into your agent's skills folder, for example `~/.claude/skills/book-craft`.

Then start a new session. You need Python 3.9 or newer, and Chrome or Edge for the PDF. There is nothing else to install and no API key.

## What to send

> Edit this book for publication in Iran, رقعی, copyedit and line edit. Here is my last book before and after its edit; do this one the same way.

Send the Word file rather than a PDF, and say the country, the readers, whether a publisher is involved, and how deep the edit may go.

## How it works

| Step | What happens |
| --- | --- |
| Research | Finds the current spelling, punctuation and publishing rules of the country, and records each with its source and how sure it is |
| Learn | Measures an approved before-and-after pair, if you have one |
| Fix | A script corrects spacing, characters and punctuation. It leaves formulas, links and marked passages alone |
| Sample | Edits a few pages for you to approve |
| Edit | Chapter by chapter: structure, sentences, consistency |
| Guard | A script lists numbers, names, quotations, notes, formulas and paragraphs that disappeared or appeared, and compares the voice before and after |
| Build | Print PDF and Word file. It refuses while a question is still open in the text |

## Limits

- It is an editor's assistant. Have a person proofread the book, and order a printed proof.
- It does not guarantee facts, clear permissions, or obtain an ISBN, فیپا or a permit. It lists them.
- In the PDF, notes are at the end of each chapter. In the Word file they are real footnotes.
- The interior is black and white, without bleed, and the PDF is not PDF/X. There is no cover, index or EPUB.
- Formulas are plain Unicode. For a book full of fractions and matrices, set the pages in Word or LaTeX.
- The Word file was checked by its structure and in macOS's own reader, not in Microsoft Word.
- The checks for Arabic, Turkish, German, French, Spanish and Russian have been tried on single sentences only, not on a book.

What was tested, and how: [docs/TESTING.md](./docs/TESTING.md).

## Private manuscripts

The scripts run on your computer and send nothing anywhere. Your agent does read the text, under the terms of the model you use. The skill tells it not to put manuscript text into web searches or public places.

## Credits

The rules come from the sources listed in each [reference file](./skills/book-craft/references). Ideas came from [haowjy/creative-writing-skills](https://github.com/haowjy/creative-writing-skills) (a separate reader for finished chapters), modootoday's book-style-sheet-copyedit (settle a variant, then scan again) and [mcoville/Novel-Editing-Automation](https://github.com/mcoville/Novel-Editing-Automation) (editing in stages). No code or text was copied from them.

## License

[MIT](./LICENSE). The Vazirmatn font is under the [SIL Open Font License](./skills/book-craft/assets/fonts/OFL.txt).
