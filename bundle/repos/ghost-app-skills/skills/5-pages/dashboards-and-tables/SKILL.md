---
name: dashboards-and-tables
description: "Build an overview page: a few numbers that matter, honest charts, and lists you can search, sort and download. Use when someone says make a dashboard, an admin page, show my sales, orders or users, a table that works on phones, filters, a chart, export to Excel, the numbers are wrong, or the list is slow. Covers empty, loading and error states and filters kept in the address."
---

# Dashboards and tables

At the end there is a page that answers "what must I do now, and is it going well?" in ten seconds.
Its numbers can be checked, its list works on a phone, and a link opens the same view for a colleague.

## Do it

1. **Ask what people do with it.** Finish this sentence for every number: "When this goes up, I will ...". No end to the sentence: leave the number out. Four numbers at most: first the ones to act on (late, waiting, failed), then the ones to compare (time, money).
2. **Write one meaning per word before any code**, and use it everywhere:

   ```text
   Late         promised before today, and not ready. Promised for today is not late yet.
   In the shop  not collected.
   Finished     the money of work that became ready, tax included, last 28 days. Compare with the 28 days before.
   Today        begins at midnight in the shop's time zone (Europe/Amsterdam), not in UTC.
   ```
3. **See the example run**, then take over what you need:

   ```bash
   node scripts/board-tests.mjs demo /tmp/board      # writes board.html, pictures, a CSV and report.txt (needs playwright)
   ```

   Page: [references/board.html](references/board.html). Open it in a browser, also with `?demo=slow`, `?demo=empty` and `?demo=error`. The questions to PostgreSQL: [references/numbers.sql](references/numbers.sql).
4. **Each number says**: name, number, unit, over what time, and a comparison. Take the middle value (median) for times, because one bike that waited 90 days ruins an average. A number you can act on is a link to exactly those rows. Red is for "do something now", never for decoration.
5. **Choose the picture by the question.** Often a number or a table is better than a chart.

   | Question | Picture |
   |---|---|
   | How much in each week or month? | upright bars, from zero |
   | How does it move, day by day? | line |
   | Which is biggest? | lying bars, sorted, names on the left |
   | Part of a whole, 2 to 4 parts? | one bar in parts, or just "62 of 80" |
   | Exact values? | a table |

6. **Charts tell the truth.** Bars start at zero. One scale per chart, never two axes. Weeks with nothing stay in, as an empty place. The week that is not over looks different and says so. A gap in the data is a gap, not a zero. One color is enough for one kind of thing. The title says what is counted. Put the same values in a table below, for blind people and for copying.
7. **Ask the database once** for numbers that stand together, or they belong to different moments:

   ```sql
   select count(*) filter (where done_at is null and promised < $2)      as late,
          count(*) filter (where status <> 'collected')                  as in_shop,
          coalesce(sum(price_cent) filter (where done_at >= $3), 0)      as cents
   from repairs where shop_id = $1;
   -- $1 comes from the signed-in user, never from the address; $2 is today in the shop's time zone; $3 is 28 days ago
   ```

   For weeks with nothing: start from `generate_series`, then `left join`. See `numbers.sql`.
8. **The list.** Search, one or two filters, sort by pressing the column's name, 10 to 50 rows, "13 repairs", next and previous. Names left, amounts right, with `font-variant-numeric: tabular-nums`. Always sort by a second, unique column, or rows with the same date jump between pages. Search, sort and cut on the server from about 500 rows on.
9. **What you chose stands in the address**: `/repairs?status=late&order=-price&page=2`. Then reload, back button, bookmark and "look at this" all work.
   - Leave out what is normal, to keep addresses short. Another filter goes back to page 1.
   - Choosing a filter: `history.pushState`. Typing: `replaceState`, or the back button needs ten presses.
   - Only known words get through. The column to sort by comes from a fixed list in your code. Everything else goes into the query as a parameter.
   - Answers can come in the wrong order. Number your requests and throw away an answer that is not the newest.
   - A search word can be a customer's name, and it now stands in the address too. Write only the path to your logs and visitor counts, never the part after `?`, and send the header `Referrer-Policy: same-origin`. Is that not possible: keep the search word out of the address.
10. **On a phone** each row becomes a small card: name and state on top, details below, no sideways sliding. Same HTML, CSS only, below 768 pixels. Give the elements `role="table"`, `row`, `cell`, because `display: grid` can take the table away from screen readers. Add an "Order" menu there, as the column names are gone. If people must compare many columns, keep the table, let only the table slide, and hold the first column with `position: sticky`.
11. **Five states, not one**: loading (gray lines in the shape of the list, only the first time; later keep the old rows, half faded), empty shop (what comes here, and the first step), nothing found (say so, one press shows all), failed (the rest of the page stays, "Try again" keeps the filters), and full.
12. **Download** gives *all* chosen rows, not this page, and the button says how many. For CSV: quote cells with commas or line breaks, double the quotes inside, begin with `\ufeff` so Excel reads é and ś, and put `'` before text that starts with `=`, `+`, `-` or `@`, or a customer called `=1+1` runs as a formula. Check on the server who may download, and write down who did when it holds personal data.

**In Next.js** (15 and newer): the page is a server component, `const p = await searchParams`, check the values (`?status=a&status=b` arrives as a list, so test that it is a text), ask the database there. Filters are a client component that calls `router.push` or `router.replace`. In every other framework: the address is the state, the server reads it. A chart library is fine for lines with many points; for 12 bars plain HTML is enough and weighs nothing.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "Nice, and now?" | Twelve equal boxes | Step 1: four numbers, the urgent one first |
| "This says 13, the list says 9" | Two meanings of one word | One rule, one place in the code |
| A drama that isn't one | The axis starts at 180 | Bars from zero |
| "We crash every Monday" | The new week is drawn like a full one | Mark it: not over yet |
| December looks busy without a break | Empty weeks are left out | `generate_series` |
| Orders of 00:30 on the wrong day | Days counted in UTC | `at time zone` of the shop |
| Rows twice, or never | Sorted by date only | Date, then the number |
| Results flicker back while typing | An old answer came late | Number the requests |
| `NaN%` on the first day | Divided by zero | Say "No data" |
| Table cut off on the phone | A wide table squeezed | Cards, step 10 |

## Look

- Take three numbers from the page and count them yourself with another query. They must be equal, to the cent. Do it once at 00:30 shop time too, or with a changed clock.
- Copy `scripts/board-tests.mjs` and change it for your page. It counts everything again from the raw rows, compares bar heights, walks through all pages to find double rows, and tries link, reload, back, slow answers, empty and failed. The example passes 23 checks.
- Look at the pictures at 390 and 1280: which thing do your eyes meet first? It must be the thing to act on. Is there a number without a unit or a time?
- Put in the longest name and an amount of 1,234,567.89 (`break-ui` helps).
- Points out of 10. **10**: the person knows after ten seconds what to do, every number can be opened and checked, and it stays calm when empty, slow or broken. **7**: right, but nothing tells you where to begin. **4**: pretty charts nobody acts on. Mend the weakest thing first, then look again.

## Works well with

`queries-and-indexes` (when the list is slow), `row-rules-and-supabase` and `roles-and-teams` (who sees which rows), `api-design`, `break-ui`, `mobile-native`, `errors-and-logs`, `fast-pages`.

Tried with Node 22.24, Playwright 1.63, Chromium 159 on Linux and PostgreSQL 16; the shop and its data are invented.
Not tried: opening the CSV in Excel, a real screen reader, a table with over 10,000 rows, Safari and Firefox, and the lines about Next.js.
