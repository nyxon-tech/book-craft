# Manuscript format and layout

## Markdown the tools understand

| Write | Get |
| --- | --- |
| `# پیشگفتار {.front}` | a front-matter section: letters or roman numerals, before the contents |
| `# فصل اول: برگ` | a chapter, opening on a recto page |
| `# منابع {.back}` | a section after the chapters |
| `##`, `###`, `####` | headings inside a chapter |
| `**bold**`, `*italic*` | emphasis (Persian print prefers bold to slanted letters) |
| `text[^1]` and, on its own line, `[^1]: note` | a note: at the foot of the page in Word, at the end of the chapter in the PDF |
| `- item`, `1. item` | lists; numbering continues across blank lines |
| `> …` | a long quotation |
| `***` | a break between scenes |
| a table with a `\| --- \|` line | a table; wide ones are shrunk to fit |
| `![caption](images/a.png)` alone | a figure with its caption; PNG or JPEG |
| `$a² + b²$`, `x^{n}`, `a_{1}` | a formula kept left to right and unbroken |
| `::: box نکته:` … `:::` | a box with a label |
| `::: verse` … `:::` | one line per line; `half // half` sets a Persian couplet side by side |
| `::: center` … `:::` | centred lines |
| `::: arabic`, `::: raw` … `:::` | text the checker must not touch |

Formulas are Unicode, not LaTeX: `\frac` and matrices are not drawn. For a book full of them, edit here and set the pages in Word, LaTeX (XePersian for Persian) or Typst.

## book.json

```json
{
  "title": "…", "subtitle": "…", "author": "…", "translator": "…", "editor": "…",
  "lang": "fa", "trim": "raqi", "publisher": "…", "opening": "به نام خدا", "dedication": "…",
  "copyright": ["one line each", "only what is true"],
  "font": "Vazirmatn", "font_files": ["fonts/Regular.ttf", "fonts/Bold.ttf"], "font_size": 11, "leading": 1.85,
  "margins": {"inside": 20, "outside": 15, "top": 20, "bottom": 20},
  "contents": true, "contents_title": "فهرست", "contents_depth": 2, "half_title": true, "chapter_start": "recto"
}
```

Only `title`, `author` and `lang` are required. Unknown keys are refused, so a typing error cannot pass unseen. Sizes are in millimetres. `opening`, `dedication` and `copyright` put words in the author's book: use only what they gave you or agreed to, and ask a Persian author whether they want «به نام خدا».

`trim`: raqi (رقعی), vaziri (وزیری), paltoi, jibi, kheshti, rahli, a4, a5, b5, 5x8, 5.5x8.5, 6x9, 7x10, 8.5x11, or `[width, height]`. The inside margin is checked against the number of pages. `"chapter_start": "any"` saves blank pages in a short book.

**Fonts.** Vazirmatn (OFL) is included: clear, but a screen face. For a literary Persian book propose a naskh the publisher has a licence for, and pass its files in `font_files`. For English the default is Georgia; a book face such as EB Garamond or Libertinus (both OFL) reads better in print. Check a font's licence before embedding it.

## After building

- PDF: look at every page. Convert pages to images if you cannot open a PDF.
- Word: the user updates the contents field once (right click, Update Field). Word shows Persian digits in page numbers only when its numeral setting is Context or Hindi. Check in Word that the wide margin falls on the binding side.
- `--force` replaces the files of an earlier build. If someone has worked on `book.docx`, build into another folder.
- `--draft` prints with open questions still in the text, for review only.

## Limits

- Notes in the PDF come at the end of each chapter, because the browser cannot place footnotes. For notes at the foot of the page, make the final PDF from the Word file.
- No index, no bleed, no PDF/X, no vertical text, no EPUB.
- Page breaks are good but not a typographer's. For a trade edition hand the Word file to a designer.
