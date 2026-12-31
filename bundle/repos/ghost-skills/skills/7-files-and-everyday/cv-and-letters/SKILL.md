---
name: cv-and-letters
description: "Write a CV and a cover letter from what the person really did, one page each, as PDF and text. Use when someone says: make my CV or resume, I need a job application, write a cover letter, here is the job advert, my CV is too long, I have no experience, make this sound better. Honest numbers only, readable for people and for hiring software."
---
# CV and letters

At the end the person has `cv.pdf`, `letter.pdf` and `cv.txt` for web forms: one page each, fitted to one job.
Every line is true and the person can talk about it for two minutes.

## Do it
1. **Take what is there** (old CV, advert, notes). Then ask at most 5 questions, all in one message, only those not answered yet:
   1. Which job? Please paste the advert, or name the kind of job and the country.
   2. Your last jobs, courses or unpaid work: where, from which month to which, what did you do all day?
   3. What is better, faster or calmer because of you? How do you know (a list, a count, a word from the boss)?
   4. What can you use: machines, programs, languages, licences, certificates?
   5. Is there something you want to leave out or explain (a gap, a change of field)?
2. **Read the advert.** Write down 5 to 8 things it asks for. Mark each: has it, has something near it, does not have it. Use the advert's word where it is true: if it says "stock control" and the person did that, do not call it "keeping things tidy".
3. **Write each line as deed, thing, result:** "Cut thrown-away bread from about 30 to 12 loaves a day with an evening list." Start with a verb, one line, two at most. 3 to 5 lines for the newest job, 1 or 2 for old ones.
4. **Numbers only if true.** Ask "how do you know?" The answer goes into `"proof"` in the JSON; it is not printed. No proof: write it without the number, or "about 30" if it is an honest guess of the person. Never think of a number yourself.
5. **Order:** name, the job wanted, town, mail, phone; profile (2 or 3 lines); experience, newest first; education; skills; languages. New to work: education and projects first, then clubs, helping, summer jobs.
6. **Letter, 150 to 300 words, four parts:** what they need and that you do it (no "I hereby apply"); one true story with a result; what you do not have yet and how you deal with it, only if they ask for it; why this place, when you can start, a next step.
7. **Make the files:**
   ```
   python3 scripts/make_cv.py example > person.json     copy, then fill in
   python3 scripts/make_cv.py OUT person.json           cv.pdf, letter.pdf, cv.txt
   ```
   `ASK` lines must be settled with the person, `KNOW` lines are good to know. One page is found by itself, letters never under 9.5 pt; if it does not fit, cut the oldest lines. More than about ten years of work: two pages are fine (`"pages": 2`). For another language set `"words"` (all headings and "now"); `STOP` names a wrong date, a missing part or a letter that no font here can write; for the US `"paper": "letter"`. No tools: give the text in the order of step 5 and let the person paste it into a plain one-column page.
8. **Hand over with three questions:** Is every line true? Which line would you not like to be asked about? Is your mail address and phone right?

**Leave out** unless the advert or the custom of the country asks: photo, birthday, married or not, children, religion, health, nationality, full street, ID or bank number. In the UK, Ireland, the US and Canada a photo is normally left off; in some other countries it is still common but seldom a must. Say that it differs, let the person decide.
**For hiring software:** one column, real text, normal headings, dates as 04/2023, no tables, no text in pictures, no bars for skills, no hidden words. Nobody can promise that a program likes it.
**A gap:** one calm sentence: "2024: cared for a family member." No need for more, and no false dates to hide it.

**Before and after**
| Before | After, if it is true |
|---|---|
| Responsible for the till | Counted the till every evening; no open difference in two years |
| Helped with social media | Took and wrote two posts a week for the bakery's page |
| Good team player | Trained every new colleague at the till and the coffee machine |
| Passionate about customers | Knew the regular guests' orders; asked for by name |
| I am writing to apply for the position | Your advert asks for someone who can run the early shift. I do that today. |
| No experience | Ran the cake stand at the school fair: 4 helpers, prices, change |

## Good and bad
| People notice | Why | Mend it |
|---|---|---|
| "This could be anybody" | words like dynamic, motivated | take them out, put a deed there |
| "How did you get 40 %?" and silence | number made up or grown | step 4 |
| Read in 10 seconds, nothing stays | all lines the same weight | the best line first in each job |
| Letter repeats the CV | no story | one story that the CV has only as a line |
| "They want X, do you have it?" | the hole was hidden | say it plainly, with the plan to learn it |
| Wrong firm in the letter | old letter used again | the script looks for the firm's name; read it aloud too |
| Tiny letters, no air | nothing was cut | cut, do not shrink |

Never write a job, grade, certificate or reference that is not real, and no reference in the name of somebody else. Say kindly that it can cost the job later, and find the true thing next to it.

## Look
Turn both PDFs into pictures and look: name first, sections easy to see at arm's length, nothing cut, dates in one line on the right, no lonely word on a second page, page 60 to 95 % full. Then copy all text out of the PDF: is the order right, are special letters right (ł, ş, ö)? Read `cv.txt` once from top to bottom.

Score out of 10: true 3 (each line can be explained), fits this job 3 (what they ask for is found in 10 seconds), clear 2 (deeds, not adjectives), looks 2 (calm, one page, no mistakes). A 10: a stranger can say after 10 seconds who this is and why to invite them. Mend the weakest first, then look again.

## Works well with
`words-that-work` (short lines that say something), `pdf-files`, `word-files` (if they want a Word file: same order, one column), `look-it-up-and-check` (what is usual in that country, who the firm is), `plan-anything` (dates of a job search).

Tried here: the script with Python 3.11 and 3.13 and reportlab 5.1: an invented baker with letter, German headings with Polish and Turkish letters, US paper, 6 jobs on one page, 18 jobs (refused as too long); text copied out again in the right order; pages looked at as pictures.

Not tried: real hiring software, writing from right to left, Chinese, Japanese or Korean (give a font of your own in `"font"`).
