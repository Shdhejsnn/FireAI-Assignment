# Working notes (raw material for RESULTS_A.md and AI_USAGE.md)

## 29 Dec: version 3, Gemini writes the FY 2024-25 rules (gemini-3.1-flash-lite, high thinking)
| Attempt | Result on 209 cases | What was wrong |
|---|---|---|
| 0 | not valid Python | code came back as one long line; safety check refused it (loud) |
| 1 | 8 right, 201 crashed | Decimal x float (loud); also rounding to 1 and no marginal relief |
| 2 | 180 right, 29 wrong with no error | marginal relief used the new surcharge rate, not the lower one (SILENT) |
| 3 | see tests | after a second review |
Review comments given to Gemini: project_a/engines/compiled/fy2024_25_review.md

## 29 Dec: model choice for version 2, 14-case pilot
3.5-flash-lite medium 7/14; 3.5-flash-lite high 12/14; 3.1-flash-lite medium 13/13 (1 timeout).
Gemini 4 Hydrogen, Helium, 3.8 Flash, 3.6 Flash: no answers (timeouts and 503).

## 29 Dec: plain-language reader (gemini-3.1-flash-lite, low thinking)
| Step | 50 descriptions | Guessed when it should ask (of 25) | Wrong facts used |
|---|---|---|---|
| First version (after not counting 80C = 0 as wrong) | 46 | 2 | 0 |
| Separate quote for the period (needed for multi-turn chats) | 44 | 3 | 1 |
| Added rules: skipped topics, city names | 46 | 1 | 0 |
The last step was made after seeing the misses, so 12 fresh messages were written before testing it: 11 of 12 right, 1 guess.
Remaining guesses: two different cities in one message; "kiraye" (only kiraya is in the word list).
Caught by the evidence check: "18 LPA" read as a salary of Rs 18.

## 29 Dec: full measurement, FY 2024-25 (results/project_a.json)
Version 2 (gemini-3.1-flash-lite, medium): 48 of 60 right, 12 wrong with no error, 2 wrong regime advice.
Same person asked 10 times (surcharge-39): 6 different old-regime taxes, from 18,36,250 to 2,12,34,850; right answer 1,93,86,250 came once.
Writing version 3 cost about USD 0.05 in total, once.
AI mistake caught: my own clause check wrongly refused "First Schedule", which made Gemini look less traceable than it was.
API keys: a second project's key was offered; not used, because Google's terms forbid getting around rate limits.
