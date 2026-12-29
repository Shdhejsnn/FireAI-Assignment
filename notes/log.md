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

## 29 Dec: official calculator, AY 2025-26, 35 cases (tests/official_checks.csv)
Entered by a browser script in the Advance Calculator, each field read back. 69 of 70 taxes match "Balance Tax Payable".
The one difference (small_and_rounding-8, old regime, Rs 10): the calculator does not round income to the nearest 10 and drops paise at every step (cess is rounded down in 70 of 70). We keep the law's rounding.
Claude first blamed income rounding alone; a test of that explanation failed, which led to the full reason.
It refused 80C above 1,50,000 and 80CCD(1B) above 50,000, which confirms those limits; the maximum was entered instead.
Not checked by it: it has no HRA section and one 80D box, so HRA and 80D were entered after our own rule. Those limits rest on the law text only.
AI mistake caught: after the pilot, Claude said our tax rounding was wrong. It had read the "Total Tax" line, not the payable line.

## 29 Dec: nine more edge cases (218 in total)
Rent around 10% of basic, and deductions larger than the salary. Versions 1 and 3 give the right tax on all nine.
Version 3's explanation did not add up in 2 of them. One more Gemini attempt (22 s) rewrote the whole file, did not fix it,
and lost the law section on every slab. Fixed by hand in six lines instead. Version 2 was not sent these nine.
