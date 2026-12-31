---
name: word-files
description: "Make or change a Word document (.docx) with real headings, contents, tables, pictures and page numbers. Use when someone says make a Word file, put this in Word so that my colleague can edit it, change these names in my document, fill in this template, mend the layout, add a contents list, or what is in this docx."
---
# Word files

At the end you have a .docx that others can go on writing in: change one style and the whole file follows.
Or you have the person's own file with new words in it and its look unbroken.

## Do it

1. **Is Word the right end?** Word is for text that others change. For reading or printing only, make a PDF (`pdf-files`). For numbers that must add up, a spreadsheet (`spreadsheets`). Ask at most one question: who will change it later?
2. **Plan with headings.** Write the headings first, as a list. Reading only them should tell the story. Two levels are enough up to 20 pages.
3. **Use styles, never paint.** A heading is the style "Heading 1", not big bold letters. Space comes from the style, not from empty lines. A list is "List Bullet" or "List Number", not typed dashes. That is what makes contents lists, screen readers and later changes work.
4. **Good starting values:** A4 or Letter, margins 2.3 cm, text 11 pt with line height 1.2 and 7 pt after a paragraph, title 26, headings 17 and 13, tables 10, captions 9.5. One font that others have too (Calibri or Arial). One accent colour.
5. **Build it.** Write a JSON file like `references/example.json` and run:

```
python3 scripts/make_docx.py build my.json my.docx
```

```
{"title": "Plan for the street party", "subtitle": "Saturday, 12 June", "lang": "en-GB", "page": "A4", "blocks": [
  {"h1": "What we still need"}, {"p": "We have tables for 40. **We need 20 more chairs.**"},
  {"table": {"caption": "Who brings what", "head": ["Who", "What", "Pieces"], "align": "llr", "rows": [["Ines", "Chairs", "12"], ["Tom", "Lamps", "6"]]}},
  {"h1": "Next steps"}, {"steps": ["Ask the town for the paper.", "Print the sign."]}]}
```

   It gives real styles, a contents list that Word can refresh, tables whose head comes back on each page, lists that start at 1 again, words for blind readers on each picture, and "Page 2 of 7" in the footer, in the language of `lang`. `STOP` names what is wrong in the JSON.
6. **Contents list:** the page numbers come from LibreOffice, if it is there. Word may break lines a little differently, so tell the person: "Click the contents list and press F9 to refresh it."
7. **Check, then look at the pages** (see Look). Hand over the .docx, and a PDF next to it if they will also print it.

### Change a file that exists

Never build the person's file again from its text: that throws away their look. Change only what they asked for.

```
python3 scripts/edit_docx.py show    theirs.docx                          read it: styles, tables, headers
python3 scripts/edit_docx.py replace theirs.docx new.docx words.json      {"{{name}}": "Mira Olsen", "3 May": "10 May"}
python3 scripts/edit_docx.py check   new.docx
```

- Word cuts sentences into pieces inside the file. A simple search and replace misses `{{name}}` or loses the bold. The script joins the pieces, finds the words, and keeps the look of the first letter.
- It prints how often each word was found. `NOT FOUND` means: go back and look, do not shrug.
- New paragraphs: copy one that already looks right and change its words, so that it has the same style.
- Tracked changes and comments belong to people. Leave them, and say that they are there.
- Contracts: change only the words you were asked to change, list each change with old and new, and never sign.
- An old .doc file: open it in Word or LibreOffice and save it as .docx first.

### No tools at all

Give the text with clear headings, ready to paste, and these words: "Paste it into Word. Click a heading, then choose Heading 1 or 2 under Styles. Then References, Table of Contents, Automatic Table 1. Insert, Page Number, Bottom of Page."

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "I made one word bigger and all is crooked" | Look was painted by hand | Give each kind of text its style, then change the style |
| Contents list is empty or says "Error" | Headings are only bold text, or it was not refreshed | Real heading styles, then F9 |
| The second list begins at 4 | Both lists share one counter | A new counter for each list (`make_docx.py` does it) |
| Table without a head on page 2 | The head is an ordinary row | Table, "Repeat as header row" |
| A row is cut in two by the page | Rows may break | Forbid it for the row |
| Other letters on another computer | The font is not there | A common font |
| `{{date}}` still in a letter that was sent | Nobody looked in header, footer or table | `check` finds blanks in all of them |
| Picture jumps around | It floats | Put it in line with the text |

## Look

```
python3 scripts/edit_docx.py pictures my.docx pages 80
```

This needs LibreOffice and pdftoppm. Open every picture. Look for: a heading alone at the foot of a page, a table wider than the text, columns so thin that words break, a caption away from its picture, an empty last page, the right page numbers in the contents. For a changed file put old and new side by side: only the asked words may differ. If you cannot make pictures, say "I did not see the pages, please open it once".

Score out of 10. A 10: `check` finds nothing, the headings alone tell the story, changing "Heading 1" once changes all of them, each number is right, and nobody can tell a computer laid it out. Mend the weakest thing first, then look again.

## Works well with

`pdf-files` (a copy to print), `cv-and-letters`, `invoices-forms-and-lists`, `spreadsheets` (numbers for the tables), `long-files-to-short`, `words-that-work` (better sentences), `look-it-up-and-check`.

Tried here: Python 3.13 with python-docx 1.2.0 and Pillow 13; pages looked at with LibreOffice 24.2, where Carlito stood in for Calibri (same widths). Both demos ran, a German paper with a table over 3 pages, and broken files; words cut into pieces were replaced in text, table and header, with bold kept.
Not tried: opening the files in Microsoft Word itself, text boxes, writing from right to left, making tracked changes or comments.
