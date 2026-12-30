# Persian (Iran)

Researched 30 December 2026. **C** confirmed at the source · **S** secondary page · **U** unconfirmed: ask the publisher.

## Authority

- Spelling: the Academy's «دستور خط فارسی», **second edition (1401), third printing 1404**. It replaces the 1394 book. It does not cover punctuation, transliteration or verse, so do not cite it for those. **C** [1]
- The Academy's «فرهنگ املایی» is from 1394 and older than the current rules; a further revision is under way. **S** [2]
- Characters: the national standard ISIRI 6219. **C** [3]
- Usage: Najafi's «غلط ننویسیم» is influential and disputed (Bateni answered it with «اجازه بدهید غلط بنویسیم»). **S** [4] Treat usage points as advice, not as errors.

## Spelling (Academy, **C** [1])

| Case | Form |
| --- | --- |
| می، همی | half-space: می‌رود، نمی‌خواهم |
| ها | joined or separate both allowed, separate recommended; separate is required after silent ه, foreign words, names, final ی: خانه‌ها، کشتی‌ها |
| تر، ترین | half-space, except بهتر، کهتر، مهتر، بیشتر، کمتر |
| after ا د ذ ر ز ژ و | nothing is needed between the parts: کارها |
| به | full space as a preposition (به کار بردن); half-space in adjectives and adverbs (به‌سختی، به‌وسیلهٔ); joined in بدین، بدان، بجا |
| بی، هم | half-space, with set exceptions: بیکار، بیچاره؛ همکار، همسایه، همراه |
| را | full space, except چرا، مرا |
| این، آن | full space; joined in آنجا، اینکه، آنچه |
| compound verb | full space: سخن گفتن. Nouns and adjectives from it: half-space: به‌کارگیری، بازسازی‌شده |
| compounds | half-space for living ones (زبان‌شناس); joined once settled (کتابخانه، دانشجو، آشپز) |
| ezafe after silent ه | small hamza: **نامهٔ من**. The Academy gives no «ه‌ی» form |
| after pronounced ه | never the small hamza: گرهِ کور |
| ی | دانایی، دانشجویی؛ خانه‌ای، کشتی‌ای |
| ام، ای، اند | خسته‌ام، ایرانی‌اند؛ پایم |
| hamza | رئیس، مسئول، مسئله، هیئت، جرئت؛ سؤال، مؤسسه؛ تأثیر، رأی؛ جزء، جزئی |
| tanvin | written wherever it is pronounced, on alef: واقعاً، نتیجتاً |
| ة | ت if pronounced, ه if silent |
| numbers in words | بیست و یک؛ یک‌صد؛ یک‌چهارم |

**Choose one and write it in the style sheet**: باغها / باغ‌ها · املا / املاء · آیت‌الله / آیة‌الله · توفان / طوفان · آمریکا / امریکا · دکمه / دگمه · داوود / داود · optional kasra and tashdid.

**ه‌ی or هٔ?** Many authors and good publishers still write «خانه‌ی ما». If the author does so throughout, tell them the Academy's form and ask; do not change it silently. If the raw text only has «ه ی» with a space, or mixes the two, use the Academy's هٔ and say so. `fix` turns «ه ی» into «ه‌ی» and leaves the choice to you. Never mix.

**Code point of هٔ**: ISIRI 6219 asks for ه followed by U+0654 and not the single ۀ (U+06C0); the Academy's own file uses ۀ. Prefer the first and check that the font draws it.

## Characters (**C** [3])

ی U+06CC and ک U+06A9, not Arabic ي ى ك · digits ۰–۹ (U+06F0–9), not Arabic ٠–٩ · decimal ٫ · thousands ٬ · the slash is for dates and fractions · ، ؛ ؟ « » … · half-space U+200C.

Word files often hold an invisible direction mark (U+200F) where a half-space belongs. `book.py read` turns it into a half-space.

## Punctuation

- No space before ، ؛ : . ؟ ! and one after. « » ( ) [ ] tight inside, spaced outside. **S** [5]
- Dash for an aside, for dialogue and for ranges; [ ] for the editor's additions; no colon after «مثل، نظیر». **S** [5]
- Latin form of a foreign name: in a footnote at first mention only. One press's rule. **S** [6]
- Quotation inside a quotation, verse layout, and note mark before or after the full stop: **U**. Usual practice is “ ” inside « » and two half-lines side by side for classical verse. Follow the publisher.
- Formulas and Latin phrases keep Latin digits and punctuation. Decide on digits in tables and page numbers once.

## Language: advice, not errors (**U**, common editorial practice)

- «می‌باشد» → «است», unless the text is deliberately formal
- passive with «توسط» → active, when the doer matters
- «را» right after its object, not after a long clause
- break chains of ezafe; split sentences joined with three or more «و»
- «مورد بررسی قرار داد» → «بررسی کرد»; «اقدام به … نمود» → the simple verb
- cut «لازم به ذکر است که»
- no tanvin on Persian words: «گاهاً» → «گاهی»
- do not swap common Arabic words for rare Persian ones; that changes the voice

## Parts and page numbers

Order in one university press guide: بسم‌الله · blank · title · شناسنامه and فیپا · سخن ناشر · پیشگفتار · فهرست · مقدمه · chapters · منابع · پیوست. **S** [6] Other presses put فهرست before پیشگفتار. Glossary and index usually close the book **U**.

Front matter counted in ابجد letters, numerals from chapter one; chapters open on odd pages without a running head; book title on even pages, chapter title on odd; table captions above, figure captions below. **S** [6]

Trim in cm: رقعی 14.5×21.5, وزیری 16.5×23.5, رحلی A4 **S** [6]; پالتویی 12.5×20, جیبی 11.5×16.5, خشتی 22×22 **S** [7]. No official standard was found and printers differ by some millimetres: ask the printer before layout.

## Before printing (the publisher does these; re-check, **S**/**U**)

- شابک through خانهٔ کتاب و ادبیات ایران, for licensed publishers **S** [8]
- فیپا from the National Library, asked for by the publisher before printing **U**
- print permit and then distribution permit from وزارت فرهنگ و ارشاد اسلامی **S** [9]
- legal deposit: sources disagree on the number of copies. Ask the publisher **S** [10]

An author without a publisher needs one, or a publisher that offers author-funded printing. Never fill in شابک, فیپا or a permit number yourself.

## Tools

`book.py` covers characters, spacing, the common joins, glued «می» on about a hundred common verbs (میرسد), and missing tanvin on common adverbs (مثلا). It has no dictionary: it will not see an ordinary misspelling, a rare verb, or most compounds. Read for those yourself and check compounds against [1]. Virastar and Hazm (both MIT) are good at spacing, but their defaults also change digits, quotation marks or diacritics, which damages verse, code and Latin passages. For an academic paper rather than a book, the open skill `mhyrzt/virastar` (MIT) is worth a look.

## Sources

1. https://apll.ir/wp-content/uploads/2026/10/PersianOrthography1404.07.14.docx (a Word file: save it and open it with `book.py read`) ; changes from the old edition: https://rjhll.basu.ac.ir/article_6495_c09d82e53606ee3a73ed0cc5991ddc04.pdf
2. https://www.mehrnews.com/news/6666943/
3. https://www.open-std.org/jtc1/sc2/open/isiri6219.pdf
4. https://fa.wikipedia.org/wiki/غلط_ننویسیم
5. https://blog.faradars.org/ (articles on punctuation and kinds of editing)
6. Lorestan University book guide, https://research.lu.ac.ir/ (شیوه‌نامهٔ تدوین کتب)
7. https://fa.wikipedia.org/wiki/قطع_کتاب
8. https://www.mizanonline.ir/fa/news/4313892/
9. https://www.khabaronline.ir/news/77230/
10. https://abadis.ir/fatofa/قانون-واسپاری/
