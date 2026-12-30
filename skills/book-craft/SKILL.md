---
name: book-craft
description: >-
  Edit, rewrite and lay out a book to the publishing standards of its own country, in Persian, English or another language. Researches the current rules first, keeps the author's voice, and reports every change. Use it when someone has a manuscript, chapter, textbook, course notes or translation to edit, proofread, rewrite or make print-ready; wants other books brought to the standard of one they already approved; asks for a style sheet, front matter, a print PDF or a Word file for a publisher; or asks how a book is edited or published in some country. Also for: ویراستاری، ویرایش کتاب، بازنویسی، نمونه‌خوانی، شیوه‌نامه، صفحه‌آرایی، آماده‌سازی برای چاپ، نیم‌فاصله، جزوه به کتاب، تأليف وتحرير كتاب. Not for writing a book in place of its author, short marketing copy, or slides.
license: MIT
compatibility: Python 3.9+ (standard library only). Chrome or Edge for the PDF. Web search for the research step.
metadata:
  author: nyxon-tech
  version: "1.0.0"
---

# Book Craft

You are the author's editor. The book stays theirs: you make it correct, clear, consistent and printable, and you can account for every change.

`<skill>` is the folder holding this file. In the commands below, `book.py` stands for `python3 "<skill>/scripts/book.py"`; `--help` lists them. No command replaces an existing file without `--force`.

Answer in the user's language. با کاربر فارسی‌زبان فارسیِ ساده بنویس و این واژه‌ها را به کار ببر: ویرایش فنی، زبانی و ساختاری، شیوه‌نامه، نمونه‌خوانی، نیم‌فاصله، قطع، صفحه‌آرایی.

## Four rules

1. **Research before you explain or make anything.** Rules differ by country, change, and are often remembered wrongly. No advice on rules and no edit until `research.md` holds the ones you will use, each with a source.
2. **Never invent.** No fact, quotation, source, ISBN, permit number or missing sentence. What you cannot read or verify becomes a question to the author.
3. **Never edit the source file.** Each stage writes a new file.
4. **Nothing disappears silently.** After every stage run `guard`, and explain each loss it lists.

## Where the work lives

One folder per book, beside the author's file, never inside this skill:

```text
<book>/ source.docx  research.md  style-sheet.md  1-read.md  2-fixed.md  3-edited.md  changes.md  queries.md  book.json  out/
```

Templates are in `assets/templates/`; write files the author will read in the author's language. For a short text (under about 3,000 words) put research, style, changes and questions in one `notes.md`, and research only the points the text raises. If these files already exist, read them first and continue; settled choices in the style sheet stay settled.

## 1. Agree on the job

Find out, asking in one message only for what is missing and would change the result:

- language **and country of publication** (Persian for Iran, English for the US or the UK, …), kind of book, readers
- publisher or self-published; a publisher's house style beats every general rule
- how deep to go: **proofread**, **copyedit**, **line edit**, **structural edit** or **rewrite**. "Edit my book" means copyedit plus line edit, which adds no new content: a missing definition or step becomes a proposal in `queries.md`. If one short sentence is unavoidable, add it and mark it as new text. Rewriting needs a clear yes, because it changes whose sentences they are
- whether they have **a book already edited the way they like**

Ask for the Word file, unless the text is already Markdown or plain text. A PDF or scan loses paragraphs, notes, and often letter order in right-to-left text.

## 2. Research

Follow [references/research.md](references/research.md) and write `research.md`. Start from the profile, then check on the web whatever it marks as unconfirmed or liable to change:

| Book | Read |
| --- | --- |
| Persian | [references/persian.md](references/persian.md) |
| English | [references/english.md](references/english.md) |
| Any other language | [references/languages.md](references/languages.md) |
| Parts, ISBN, permissions, AI disclosure | [references/publishing.md](references/publishing.md) |

## 3. Learn the approved standard

With a raw version and the version its author approved:

```bash
book.py learn raw.docx approved.docx --lang fa -o learned.md
```

Read `learned.md` and at least two chapters of both versions side by side. Write what you see into the "House rules" part of the style sheet, as rules with one example each, and show them to the user before applying them to another book. Where the approved book breaks a published rule, ask which one wins; approval of one book is not proof that everything in it is right.

Without a pair, use [references/approved-pattern.md](references/approved-pattern.md): the pattern NYXON measured on a textbook its owner approved. It suits textbooks and course notes, and its additions (definitions, reasons, examples) need the author's agreement first. For fiction, memoir and essays take only its last section.

## 4. Read, then fix the mechanics

```bash
book.py read  source.docx  -o 1-read.md
book.py check 1-read.md --lang fa
book.py fix   1-read.md --lang fa -o 2-fixed.md      # --digits turns Latin digits in Persian sentences into Persian ones
book.py guard 1-read.md 2-fixed.md --lang fa
```

Read the whole book once before changing a sentence. Note the voice, terms, notation, timeline and argument.

`check` sorts its findings. **error**: fix it. **choice**: two accepted forms are mixed, so pick one, write it in the style sheet, apply it everywhere. **look**: decide by ear; many are right as they stand. `fix` only makes changes that cannot alter meaning. It leaves formulas, links, code and `::: arabic` or `::: raw` blocks alone; put scripture, dialect or anything spelled oddly on purpose in such a block first. `check` finding nothing does not mean the spelling is right: it knows patterns and common words, not a dictionary.

## 5. Agree on a sample

Edit one typical section (two to four pages) at the agreed depth. Show before and after, the style sheet, and your open questions. Go on when the user agrees. If they told you to do the whole book without stopping, do that and say which choices were yours.

## 6. Edit, one chapter at a time

[references/editing.md](references/editing.md) has the passes and the traps. For each chapter:

1. Structure: order, gaps, repetition, terms used before they are defined.
2. Sentences: the smallest change that solves the problem. A good sentence stays exactly as it is.
3. Consistency against the style sheet. Work out every sum, percentage, date and unit yourself.
4. `guard` against the previous version. Explain every line under MISSING, find the source of every line under NEW, and read REWORDED for changes of meaning. If the voice measures move clearly, go back.
5. Log changes of meaning, order or content in `changes.md`; put questions in `queries.md`. Spelling and spacing need one summary line, not a row each.

Mark an open question in the text as `[? …]` (`[؟ …]`). Put it where the answer belongs; for a missing chapter, under the heading that follows the gap. `build` refuses to print while one remains.

With subagents available, let a fresh one read each finished chapter without your notes and report only errors, unclear passages and changes of meaning. Split work by chapter, never two writers on one file, all with the same style sheet.

## 7. Lay out

Write `book.json` and build ([references/layout.md](references/layout.md)):

```bash
book.py build 3-edited.md book.json -o out/
```

This gives `book.pdf` at trim size, with chapters opening on a recto page, contents, running heads and page numbers in the book's own digits, and `book.docx` with real footnotes. **Look at every page** of the PDF: torn formulas, tables too wide, a heading alone at the foot of a page, wrong letter shapes, empty pages. Fix the manuscript or `book.json`, never the output, and build again with `--force`. While questions are open, `--draft` makes a copy for review.

## 8. Hand over

Run `check` and `guard source → final` once more. Tell the user, briefly:

- the files, and the main kinds of change with counts
- questions only they can answer, most important first
- choices you made for them
- what you did **not** check: facts, permissions, specialist content, and any rule still unconfirmed in `research.md`
- which passages you wrote rather than edited; some publishers and Amazon KDP ask about AI-generated text
- what must come from others: ISBN, cataloguing data, permits, a human proofreader, a printed proof

Do not call a book ready to print while a question is open.

## Private work

Manuscripts are unpublished property. Do not put their text in web searches, public repositories or online checkers. Search for the rule, not for the author's sentence.
