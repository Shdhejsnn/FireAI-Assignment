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

## 29 Dec: Task 5, the change to FY 2025-26
Before updating (results/project_a_not_updated.json): versions 1 and 3 gave 188 wrong answers out of 221 with no error.
Asking for the new year before it exists fails loudly in all three (file or module not found), because each version names its year.
Shared work: new expected answers and tests for any year.
- Version 1: 6 edits in one settings file, no code change. 221 of 221 at the first try.
- Version 2: 3 edits in the law text. 39 of 60 right. No code change, but no way to be sure either.
- Version 3: Gemini round 1 took 83 s with retries (tax right in 221 of 221, explanation wrong in 218). Round 2 took 22 s: told to
  keep the arithmetic and fix only the steps, it broke the tax in 50 of 221 with no error. Kept round 1, three fixes by hand.
The 48 of 60 and 39 of 60 for version 2 use mostly different people, so they do not prove the new law is harder.
Official calculator, AY 2026-27: 24 of 24 taxes match (12 cases).
Script time is not human time: the edits were written by Claude. A person should time version 1's edit by hand.
Repeats for FY 2025-26, version 2: 3 of 5 people got the same tax all 10 times, 39 of 50 runs right (2024-25: 3 of 5, 40 of 50).
One person with a right old-regime tax of 1,92,82,250 was once told 19,99,12,500.

Task 5 times, first edit to last test, all done by Claude (AI), not by a person:
version 1: 7 s (second run on a practice copy, so the edits were already known; 221 of 221, identical to the real file);
version 2: 3 min 23 s (law text, then 60 Gemini answers); version 3: about 3 min (law text, two Gemini rounds, three fixes by hand).
Versions 2 and 3 ran at the same time and share the law-text edit. Reading the law and writing the tests are not included.

## Project B
- AI was wrong: the injector's "ZIP in another borough" picked from rows it had already spoiled, so 75 of 3,616 planted
  mistakes (2%) were really valid pairs. The unit tests passed. Caught by comparing planted pairs with the whole year.
- Planted sentences are split: "develop" may be read while writing checks, "test" is only for scoring.
- After the fix, 31 of 3,616 (0.9%) planted ZIPs still occur somewhere in the year with that borough, in 2 to 12 rows
  each (such as 11208 in Queens: 4 rows against 37,755 in Brooklyn). We keep them: they are almost surely wrong too.
- Rules on 3 May days (practice data): 98-100% of planted rows caught for all 12. The fixed 20% blank limit wrongly
  flags DHS ZIPs on 25 of 31 May days, because about a quarter of DHS rows never have a ZIP. Reason to use statistics for g.
- Rule l misses a name with no clue word before it ("Rosa Delgado let the inspector in").
- Statistics on 3 May days (practice): over 95% of planted rows for all except h (about 90%: it learned that DOT often
  closes street lights "before" they are created, so it accepts up to 312 hours) and k (about 82%, flags about 2% of normal rows).
- First tries that failed: near copies by place and time only (0% caught, neighbours drown them out) and a status model
  that ignored how often each text appears (under 10% at a usable setting).
- AI's code used fork with threads, which can freeze. Caught by a test warning; now uses "spawn".
- Gemini review, one May day (practice), 8 planted rows among 40: first prompt caught 0 of 8 for g and k. One rewrite
  fixed g (8 of 8), not k (0 of 8). Prompt frozen after that, to avoid tuning until it looks good.
- Its cost here was about $0.0045 for 40 rows, so about $110 per million rows, at about 4 seconds a request.
- AI was wrong: the injector sometimes "renamed" status to status, so nothing was planted. Two methods missing the same
  batch gave it away. The answer key was fixed, not the checks.
- Expected Gemini to win on names in text. Statistics caught 100% on unseen sentences, Gemini 98%, rules 60%.
- Daily limit of 500 Gemini requests reached on 30 Dec at about 10 am. 13 of 24 untouched samples used until it resets.
- k went from about 50% (each method alone) to 98.5% on unseen sentences: statistics skip normal text and status pairs,
  Gemini judges the rest, a rule compares. Before the statistics step, 1 to 2% of ordinary rows were flagged.
- The pipeline was first tested on the same 12 days that chose its parts. Retested on 12 other days: 99.4% (was 99.2%).
