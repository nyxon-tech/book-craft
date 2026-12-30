# Publishing: what the editor prepares and what others must supply

Researched 30 December 2026. Marks as in [research.md](research.md). This is orientation, not legal advice.

## Never invent

ISBN, cataloguing data (فیپا, CIP, LCCN), permit and deposit numbers, print run, price, publisher's name, reviews, credentials. Leave them out of the copyright page and list them as missing.

## Copyright page

Title, author and translator, copyright line with year and owner, edition and printing, publisher and address, permissions and picture credits, disclaimers if needed, ISBN, cataloguing data, country of printing. Persian books add print run, price and editor's name. A person is thanked or named only if they agreed.

## Who supplies what

| | Iran | US | UK | elsewhere |
| --- | --- | --- | --- | --- |
| ISBN | publisher, through خانهٔ کتاب | Bowker **U** | Nielsen **U** | isbn-international.org |
| Cataloguing | فیپا, National Library | CIP for publishers; self-publishers use PCN **S** | British Library **U** | national library |
| Deposit | see persian.md | Library of Congress **U** | British Library, one copy within a month **C** [1] | national library |
| Permit | print and distribution permits | none | none | check |

Each format (paperback, hardback, EPUB) normally has its own ISBN **U**.

## Rights to raise with the author

- **Other people's words, pictures, tables, exercises, lyrics, poems**: who owns them, is there permission, is the source named? Rewording a textbook chapter by chapter does not make it one's own.
- **Real people** shown in a bad light, private facts, medical or legal advice, trademarks in the title.
- **Translations** need the right to translate.
- **Course notes** belong to whoever wrote them: a student who types a teacher's lectures needs the teacher's agreement to publish.

Put these at the top of `queries.md`. You flag; the author, publisher or lawyer decides.

## AI use

- **Amazon KDP** asks publishers to declare text, images or translations *generated* by AI, even if heavily edited afterwards. Text the author wrote and AI edited or checked needs no declaration **C** [2]. Passages you wrote yourself may count as generated: that is why `changes.md` marks them.
- **US Copyright Office** (2025): purely AI-generated material is not protected; the author's own expression is, and using AI as an aid does not remove it. Applications should disclose AI material beyond a trivial amount **C** [3].
- Other publishers and countries have their own rules: ask.

## Print files

| | Amazon KDP **C** [4] | IngramSpark **C** [5] |
| --- | --- | --- |
| Inside margin | 9.5 mm to 150 pages, 12.7 to 300, 15.9 to 500, 19.1 to 700, 22.2 to 828 | at least 12.7 mm on all sides |
| Outside, top, bottom | 6.4 mm; 9.5 with bleed | 12.7 mm |
| Bleed | 3.2 mm on three sides | 3.2 mm, none at the spine |
| File | PDF, fonts embedded | single-page PDF, no printer marks, fonts embedded, 300 ppi images; PDF/X advised **S** |

`build` makes a black-and-white interior without bleed, and it is not PDF/X. For PDF/X, colour or bleed, give the Word file to a designer. The cover is a separate job with its own template from the printer.

## Ebooks

`build` does not write EPUB. KDP accepts the Word file; otherwise convert it with Pandoc and test with EPUBCheck and Ace by DAISY. Consumer ebooks sold in the EU since 28 June 2025 must be accessible: real headings, navigation, alt text, metadata; very small service companies are exempt **C** [6]. Write alt text while editing: `![description](image.png)`.

## Sources
1. https://www.legislation.gov.uk/ukpga/2003/28 · 2. https://kdp.amazon.com/en_US/help/topic/G200672390 · 3. https://www.copyright.gov/ai/ · 4. https://kdp.amazon.com/en_US/help/topic/GVBQ3CMEQW3W2VL6 · 5. https://www.ingramspark.com/blog/file-requirements-for-print-books · 6. https://www.legislation.gov.uk/eudr/2019/882
