# Other languages

Researched 30 December 2026. **C** confirmed at the source · **S** secondary · **U** unconfirmed. These are starting points: do the research in [research.md](research.md) for the country of publication before editing.

Quotation marks, decimal signs and ISBN routes follow the **country**, not only the language: de-DE and de-CH, fr-FR and fr-CA, pt-PT and pt-BR, ar-EG and ar-MA are different profiles.

`check` and `fix` have rules for ar, de, es, fr, ru and tr. Other languages get the general checks: placeholders, doubled words, notes, headings, numbering, unbalanced marks, mixed spellings.

## Arabic · right to left
- No single binding punctuation code was found; the Cairo and Damascus academies are the usual reference **U**.
- «…», or “…” **S**. No space before a mark. «و» is written against the next word.
- Digits: 0–9 in Morocco and Algeria; ٠–٩ in Egypt, Saudi Arabia, Iraq, with ٫ and ٬ **C** [1]. Do not stretch letters by hand to fill a line **C** [1].
- ي/ى and ه/ة at the end of a word need a reader; no tool decides them.
- Saudi Arabia: register with the King Fahd National Library before printing. Egypt: Dar al-Kutub **S**.

## Turkish
- TDK, *Yazım Kılavuzu* and its online rules **C** [2]. “…”, ‘…’ inside; a dialogue may open with — but not together with quotes; decimal comma, dot for thousands **C** [2].
- Apostrophe before suffixes on proper names, not on names of institutions **C** [2].
- i/İ and ı/I: always use Turkish casing. A wrong locale leaves a stray dot, which `check` finds.
- ISBN from the agency in the Ministry of Culture and Tourism; printed books may need a *bandrol* **S**.

## German
- Rat für deutsche Rechtschreibung, *Amtliches Regelwerk* 2024, in force since 1 July 2024. It binds schools and offices and guides publishers. New: the comma is required around extended *zu* infinitives **C** [3].
- „…“ with ‚…‘ inside; the comma follows the closing mark **C** [4]. Books often use »…«; Switzerland «…» and ss for ß **S**.
- ISBN from MVB **S**. Two copies to the Deutsche Nationalbibliothek, self-publishers included; print on demand has its own rule **C** [5].

## French
- Spelling: Académie française; it also admits forms from the 1990 reform **C** [6]. Choose one system for the book. Typography: the *Lexique* of the Imprimerie nationale **U**.
- France: « … » with a no-break space inside, thin no-break space before ; ! ? and no-break space before : **U**, usual practice.
- Québec: no-break space before : and inside « », none or thin before ; ! ? **C** [7]. `--lang fr-CA` leaves those marks alone.
- Titles: capital on the first word, and on the first noun after a definite article **C** [6]. Dialogue: « to open, a dash for each new speaker **S**.
- ISBN: AFNIL. Deposit: BnF, one copy **S**.

## Spanish
- RAE and ASALE, *Ortografía* (2010) **S**. «…», then “…”, then ‘…’; full stop and comma after the closing mark **S** [8]. In Latin America many start with “…” **U**.
- Dialogue with a raya: *—Tienes que irte —dijo—.* **S** [8]. Opening ¿ ¡ always.
- Titles in sentence case; decimal sign differs by country **U**. ISBN in Spain from the Agencia del ISBN **S**.

## Russian
- The 1956 rules are still named as the reference; the official list of dictionaries was changed in 2026. Whether new spelling rules have come into force could not be confirmed: check ruslang.ru and pravo.gov.ru **S**.
- «…» without inner spaces, „…“ inside; dialogue with a dash **S**. One policy on ё through the book **U**.
- ISBN from the Russian Book Chamber **S**.

## In brief
- **Italian**: «…», “…” inside **S**; ISBN from the AIE agency **C** [9].
- **Portuguese**: 1990 agreement in Portugal and Brazil **C** [10]. Portugal «…», Brazil “…” **S**; dialogue dash in both. Brazil: ISBN only from CBL **S**.
- **Urdu**: right to left, Nastaliq with generous line height, full stop ۔, digits ۰–۹ **C** [11].
- **Kurdish (Sorani)**: right to left; ە is its own letter, not ه plus half-space **C** [12]. No unified punctuation system was found: ask for house style.
- **Chinese**: mainland GB/T 15834-2011, “…” then ‘…’; Taiwan 「…」 then 『…』 **C** [13].
- **Japanese**: 「…」 then 『…』; novels usually vertical, which this skill's layout does not do **C** [14]. The author must apply for the ISBN in person; the agency refuses proxies, AI included **C** [15].

## Sources
1. https://www.w3.org/TR/alreq/ · 2. https://tdk.gov.tr/icerik/yazim-kurallari/noktalama-isaretleri-aciklamalar/ · 3. https://www.rechtschreibrat.com/regeln-und-woerterverzeichnis/ · 4. https://www.duden.de/sprachwissen/rechtschreibregeln/anfuehrungszeichen · 5. https://www.dnb.de/DE/Professionell/Sammeln/sammeln_node.html · 6. https://www.academie-francaise.fr/questions-de-langue · 7. https://vitrinelinguistique.oqlf.gouv.qc.ca/ · 8. https://www.ucm.es/ediciones-complutense/signos-ortotipograficos · 9. https://www.isbn.it · 10. http://www.portaldalinguaportuguesa.org/acordo.php · 11. https://r12a.github.io/scripts/arab/ur · 12. https://r12a.github.io/scripts/arab/ckb · 13. https://www.w3.org/TR/clreq/ · 14. https://www.w3.org/TR/jlreq/ · 15. https://isbn.jpo.or.jp
