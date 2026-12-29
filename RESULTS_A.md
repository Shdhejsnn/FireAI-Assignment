# Project A results: tax calculator, rules vs LLM

Salary income only, old and new regime, FY 2024-25 and FY 2025-26. `./run.sh` reproduces the measurements from saved
Gemini replies, without an API key. Raw numbers: `results/`. Gemini model: `gemini-3.1-flash-lite`.

## 1. Comparison (Tasks 1 to 4)

| | 1. Hand-coded rules | | 2. LLM at query time | | 3. LLM-compiled rules | |
|---|---|---|---|---|---|---|
| **Year** | **24-25** | **25-26** | **24-25** | **25-26** | **24-25** | **25-26** |
| Right to the rupee | 218/218 | 221/221 | 48/60 | 39/60 | 218/218 | 221/221 |
| Wrong with no error (silent) | 0 | 0 | 12 | 21 | 0 | 0 |
| Wrong by more than Rs 100 | 0 | 0 | 12 | 12 | 0 | 0 |
| Recommended the wrong regime | 0 | 0 | 2 | 1 | 0 | 0 |
| Same tax in all 10 repeats | 5/5 | 5/5 | 3/5 | 3/5 | 5/5 | 5/5 |
| Median latency | < 1 ms | < 1 ms | 5.1 s | 5.4 s | < 1 ms | < 1 ms |
| Cost per 1,000 requests (paid price) | ~0 | ~0 | $3.77 | $3.85 | ~0 | ~0 |
| Every rupee traced to a clause | 218/218 | 221/221 | 51/60 | 45/60 | 218/218 | 221/221 |

- **Expected answers** come from a separate calculation that shares no code with version 1 (`tests/oracle.py`), checked
  against the official calculator: 93 of 94 taxes match (47 people). The other is Rs 10 apart, because the official
  calculator drops paise at each step and does not round income (s. 288A).
- **One person asked 10 times** (24-25) got 6 different old-regime taxes, from 18.4 lakh to 2.12 crore. The right answer,
  1.94 crore, came once.
- **In 24-25, 8 of version 2's 12 wrong answers had steps that added up and named real clauses**, so tracing alone does not find them.

**Plain-language input** (50 descriptions and 12 fresh messages): Gemini plus rules handled 57 of 62 correctly, used no wrong
fact and guessed twice instead of asking. A keyword reader handled 39 of 62, used wrong facts in 6 and guessed 7 times.
Gemini plus rules takes about 2 to 4 s and costs about $0.60 per 1,000 messages.

**Limits of these numbers.** The test cases are deliberately hard, so real users would see fewer errors than version 2's rate:
for 24-25 it was right for 41 of 43 salaries up to 50 lakh. Version 2 got 60 cases a year, mostly different people, so its two
years cannot be compared directly. The official calculator has no HRA section and one 80D box, so our HRA rule and 80D limits
rest on the law text alone.

## 2. Change log: FY 2024-25 to FY 2025-26 (Task 5)

| | 1. Hand-coded rules | 2. LLM at query time | 3. LLM-compiled rules |
|---|---|---|---|
| What changed | 6 edits in one settings file, no code | 3 edits in the law text | Law text, code generated twice, 3 fixes by hand |
| Time, first edit to last test | 7 s | 3 min 23 s | about 3 min |
| What broke | Nothing | 21 of 60 answers wrong | Round 1: explanation wrong in 218 of 221, every tax right. Round 2: tax wrong in 50 of 221 |
| Silent failures after the update | 0 | 21 | 50 in round 2, caught by the tests; 0 in the final code |
| Silent failures if nobody updates | 188 of 221 | 47 of 55 | 188 of 221 |
| Asked for a year that is not there | Error | Error | Error |

- **In round 2** we told Gemini to keep the arithmetic and fix only the explanation. It fixed the explanation and broke the tax.
- **Times are the AI assistant's, not a person's.** Version 1 was timed on a second run, with the edits already known. Reading
  the law and writing the new tests are left out, because all versions share that work.
- Round 1, round 2 and the times are records of what happened (`notes/log.md`, `*_review.md`); `./run.sh` does not repeat them.

<!-- page break -->

## 3. Final design for 100,000 users (Task 6)

**The LLM reads language. Rules check, calculate and explain.**

```
message -> mask personal data -> list the facts -> check against the user's words -> enough? -- no --> ask a question
              RULE                   LLM                     RULE                      RULE                 RULE
                                                                                         | yes
                                    yearly settings file (RULE) -> calculate both regimes (RULE) -> show each step (RULE)
```

| Component | Type | Why, with our measurement |
|---|---|---|
| Mask PAN, Aadhaar, phone, email | Rule | Must happen before text leaves us; fixed patterns, no cost |
| Read the message | **Hybrid** | LLM lists facts with the user's exact words; rules reject any number not in the message. 57/62 right against 39/62 for keywords |
| Decide what to ask | Rule | The same gap gives the same question. 2 guesses in 62, against 7 for keywords |
| Calculate the tax | Rule | 439/439 right. The LLM was silently wrong in 33 of 120 and changed its answer for 4 of 10 people |
| Yearly rates and limits | Rule | A settings file with a clause for each value. The law change was 6 edits and no code |
| Explain the answer | Rule | The steps are the calculation itself, so they always add up (439/439; LLM 96/120) |
| Prepare next year's change | **Hybrid** | LLM-written code as a second opinion in testing only; see below |

**Why not ship version 3?** It ties with version 1 on accuracy, speed and cost. But every change means reviewing about 90 lines of
new code instead of a few numbers, and one requested fix silently broke 50 answers.

**Cost and speed.** At an assumed two messages per user, reading costs about **$127 for 100,000 users**. Letting the LLM calculate too
would add about $385 and 5 s per answer, and make answers less accurate. The calculator takes well under 1 ms, so one
machine is enough for it; the wait is the 2 to 4 s of reading.

**What we would add before launch** (not built):
- **Confirm the facts.** Show "salary 12,00,000 a year, rent 20,000 a month" and let the user correct it. No wrong facts in 62 messages
  still allows a true rate of up to about 5%, and a wrong fact gives a perfectly calculated wrong answer.
- **A plain form** feeding the same calculator, for when the LLM is down or over its limit. Tax season brings sharp peaks, so
  reading runs on a paid tier behind a queue.
- **Store with each answer:** the facts, tax year and settings version, so any answer can be reproduced for an audit.

**Keeping it correct through the next Budget**
1. **Never edit an old year.** Add a new settings file, with a source for each value. Every calculation names its year, so a missing
   year stops with an error.
2. **Guard against forgetting.** This is the biggest risk we measured: 188 of 221 wrong with no error. From Budget day, an alarm stays on
   until the new year's file is approved, and answers always show their tax year. (The alarm is not built.)
3. **Two independent answers.** One person edits the settings and another writes the expected answers from the law. The LLM compiles
   the same law text as a third opinion (about $0.05). Any disagreement is looked at by a person. For 25-26, its first try had all 221 taxes right.
4. **Tests decide.** At least 200 cases at the new thresholds and 30 on the official calculator must match before release. Last year's
   cases must still pass.
5. **If the law changes shape,** not just numbers (a new kind of relief, for example), the calculator code changes too, under the same tests.

**When we would change our minds:** if an LLM matched every test case, gave the same answer every time and showed a trace we could check
by rule, the cost would no longer decide it. We would rerun this same comparison.
