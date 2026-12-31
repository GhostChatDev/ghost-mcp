---
name: invoices-forms-and-lists
description: "Make invoices, offers, receipts, booking lists, checklists, certificates and menus, ready to print. Use when someone says: I need an invoice, write an offer for a customer, a receipt, a price list, a form, a checklist for my team, a table plan, a certificate for my course, a menu for my cafe. Sums are proved to the cent, numbers follow each other, your own logo goes on top."
---
# Invoices, forms and lists

At the end the person has a page that prints on one press, with sums that were worked out twice.
Nothing on it is guessed: what is missing is asked, and until then the page says DRAFT.

## Do it
1. **What is it and for whom?** Invoice, offer, receipt, credit note: `scripts/invoice.py`. Checklist, bookings, menu, certificate: `scripts/sheet.py`. Other forms: build from the rules in step 7.
2. **Collect in one message** what the table asks for. Ask for the country too.

| Paper | Must be on it | Often forgotten |
|---|---|---|
| Invoice | names and addresses of both, number, date, day of delivery, what and how many, price each, sum without tax, tax rate and tax, total, pay by when and how | the seller's tax number; the sentence why there is no tax |
| Offer | the same without tax duties, valid until, what is NOT in the price | "This is an offer, not an invoice" |
| Receipt | who got how much from whom for what, day, how paid | the tax inside the price |
| Credit note | own number, the number of the invoice it mends | never change or delete a sent invoice |
| Bookings | day, time, place, name, guests, wishes | two at the same table; keep private data short |
| Checklist | one deed a line, starts with a verb, who, when, sign | more than about 12 points: make groups |
| Menu | name, 3 to 6 words, price, what is in it | allergens: from the cook, never guessed |
| Certificate | who, what exactly, when, how long, who confirms | a line to sign by hand |

3. **Say this once, plainly:** "What must be on an invoice differs by country and by the kind of firm. Please check with your tax office or tax adviser." Look the rules up on the page of that office (`look-it-up-and-check`). In several countries (Belgium, Poland, France and Germany in 2026) invoices between firms must be sent as a data file, or soon will be; a plain PDF may then not be enough. This skill does not make such files.
4. **Number them.** One row without holes, never used twice: `2026-014`, `2026-015`. The script keeps `register.csv`, refuses a used number and tells about a hole.
5. **Make it:**
   ```
   python3 scripts/invoice.py example > invoice.json       copy, then fill in
   python3 scripts/invoice.py OUT invoice.json             the page, and a PDF of it if a browser is there
   python3 scripts/sheet.py example menu > menu.json       or checklist, bookings, certificate
   python3 scripts/sheet.py OUT menu.json
   ```
   `"kind"` is invoice, offer, receipt or credit note. `"prices_include_tax": true` for shop prices. `"logo"`: a PNG, JPG or SVG next to the JSON, the person's own. `"comma": ","` writes 1.234,50. `"words"` turns every label into another language, `"language": "de"` says which; a menu also has `"prices_word"`, bookings `"days"`, `"months"` and `"guests_word"`. `STOP` or `missing` in the answer: ask or mend, then run it again. Hand over the PDF.
6. **No PDF came out?** Open the page in a browser, print, "Save as PDF", margins "Default", scale 100 %, headers off, background on. A page of your own: `python3 scripts/page_to_pdf.py page.html out.pdf`.
7. **Any other form:** A4 (210 x 297 mm) or US Letter; margins 18 mm; text 10.5 to 11 pt, small print not under 8 pt; one colour and grey; lines to write on 8 mm apart or more; boxes 5 mm; label over the line; numbers on the right, one under the other; table heading again on each page; no line cut by a page end.

**Sums without a script:** quantity x price, rounded to the cent = line. Add the lines of one tax rate. Take the discount off. Tax = that sum x rate, rounded once. Add all. Then do it a second time from the finished page, from the bottom up. With tax inside the price: tax = price x rate / (100 + rate).

**Whole small example:** 42 m hedge x 6.35 = 266.70; 3.5 hours x 48.00 = 168.00; 18 plants x 4.95 less 10 % = 80.19. Discount 3 %: 13.04 and 2.41. Tax 20 % of 421.66 = 84.33; 10 % of 77.78 = 7.78. Total 499.44 + 92.11 = **591.55**. Paid ahead 100.00. Still to pay **491.55**.

**Never:** an invoice, receipt, certificate, ticket, doctor's note or ID that is not true, one with an earlier date than the day it is written, or one in the name of somebody else. Also not "only as a joke" if it could pass as real. For a lesson or a design test: invented names and SAMPLE across the page. A certificate comes from the one who really gave the course and signs it.

## Good and bad
| People notice | Why | Mend it |
|---|---|---|
| One cent off | tax rounded on each line, or floats | one rounding for each rate; exact decimals |
| Paid to the wrong account | copied from an old one | the person reads the account number aloud before sending |
| "What is this for?" | "Services: 450.00" | what, how many, when |
| Two invoices with one number | file was copied | `register.csv`; a name in it that starts with `=` gets a `'` in front, so that no spreadsheet runs it |
| Grey box missing on paper | background print is off | switch it on; it must also be readable without |
| Total alone on page 2 | table filled page 1 | shorter notes, or let one line go over with it |
| Checklist nobody ticks | too long, vague | under 12 points, "Oven off", not "Kitchen OK" |
| Guest gets ill | allergens guessed | only what the cook confirms; "ask us" at the foot |

## Look
Print to PDF, turn every page into a picture and look: first page, last page, and one with 30 lines. Is the total the first thing you see? Are numbers in line on the right? Does the logo sit clean? Is there a heading on page 2? Then print one on real paper, in grey.

Score out of 10: right 4 (sums, number, names, account), whole 2 (nothing from the table is missing), clear 2 (what, how much, until when in 5 seconds), looks 2 (calm, in line, prints clean). A 10: the customer pays without a question. Mend the weakest first, then look again.

## Works well with
`pdf-files` (join, send small), `spreadsheets` (all invoices of a year), `word-files` (text around an offer), `look-it-up-and-check` (the rules of the country), `words-that-work` (kind reminders to pay), `plan-anything`.

Tried here: the scripts with Python 3.11 and 3.13, no packages; 300 random invoices with 0, 2 and 3 decimals proved; an invoice of 40 lines over 3 pages, a German receipt with logo and tax inside, a German menu; all four sheets, an empty list, broken files; printed with Chrome 159 on Linux, looked at as pictures of A4, A5 and phone width.

Not tried: real paper, other browsers, any country's e-invoice format, taxes on top of taxes or withheld taxes. The note on Belgium, Poland, France and Germany comes from search results of December 2026; the pages of the offices could not be opened here.
