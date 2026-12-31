# Testing

```bash
python3 -m unittest discover -s tests
```

29 tests, about two seconds, Python only. The PDF test is skipped without Chrome or Edge. Last run: 31 December 2026, macOS, Python 3.9, Chrome 159, all passing.

They check that:

- corrections do what they say, twice in a row changes nothing more, and no word is lost
- verse, formulas, links, code and Arabic passages stay as they were
- `guard` finds a lost number, name, note or paragraph, and lists phrases cut inside a paragraph
- an open question of any length, in any place, stops the final build
- a Word file written by the skill reads back with the same content, including notes, tables and superscripts
- chapters open on odd pages, the page is the right size, and the contents page shows the right numbers
- no command overwrites the source, and none replaces an output without `--force`

## Tried by hand

- **A real Persian mathematics textbook** (40 A4 pages, 10,900 words, private): read from Word, measured against its raw version, laid out as a 55-page وزیری book. Sample pages were looked at; the first attempts had torn formulas, wide tables and lost superscripts, now fixed.
- **Both sample books**: every page looked at.
- **A blind trial**: a separate agent that knew nothing of this project was given the skill and a faulty 210-word Persian text. It edited it, kept the voice, and asked the right questions, among them that a third of 30 is not 12. It also found faults in the skill: a long question slipped past the print check, glued «می» was not seen, a second build replaced the first silently. Those are fixed and have tests.

## Not tested

- opening the Word file in Microsoft Word or LibreOffice
- a print shop's preflight, or a printed proof
- a whole book in English, or any book in the other languages
- fiction at book length
- Windows and Linux
