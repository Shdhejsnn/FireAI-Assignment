# Decision matrix

One row per component or check. The numbers come from `results/`. "Lost to" is the option we measured and rejected.

## Project A: tax calculator

| Component | Choice | Measurement that justifies it | Lost to | Honest cost of this choice |
|---|---|---|---|---|
| Hide personal data | **Rule** | Fixed patterns, no fee, works before anything leaves the machine. Not compared with another method | - | Misses formats we did not write, and does not hide names |
| Read the user's message | **Hybrid** (LLM + rules) | 57 of 62 right, 0 wrong facts | Keywords: 39 of 62, 6 wrong facts | About $0.60 per 1,000 messages and 2 to 4 s. Two guesses in 62 |
| Check the facts were really said | **Rule** | Caught "18 LPA" being read as a salary of Rs 18 | - | Rejects a correct fact if the LLM's quote is not exact, so we ask again |
| Decide what to ask | **Rule** | Same gap, same question. 2 guesses in 62 | Keywords: 7 guesses | Question wording and word lists need upkeep |
| Calculate the tax | **Rule** | 439 of 439 right to the rupee, under 1 ms | LLM each time: 87 of 120 right, 33 silently wrong, about 5 s, $3.77 to $3.85 per 1,000 | A new kind of relief needs new code |
| Yearly rates and limits | **Rule** (settings file) | The law change took 6 edits and no code | LLM-written code: 3 hand fixes and 50 silent errors in one round | 188 of 221 silently wrong if nobody updates it |
| Explain the answer | **Rule** | Every step adds up and names its law: 439 of 439 | LLM: 96 of 120 | Plain, fixed wording |
| Prepare next year's rules | **Hybrid** (LLM as second opinion) | Its first try at FY 2025-26 had 221 of 221 taxes right, for about $0.05 | Shipping LLM-written code | A person must still check every disagreement |

## Project B: bad-data checks

Caught and flagged are from the 12 test days in `results/project_b.json`. "Flagged" is the share of untouched rows.
The finished pipeline was then tested on 12 other days: 99.4% caught on average, $0.04 per million rows.

| Check | Choice | Rules: caught / flagged | Statistics: caught / flagged | LLM: caught | Why |
|---|---|---|---|---|---|
| a. Column renamed or missing | **Statistical** | 100% / 0 | 100% / 0 | 60.0% | Ties with rules, and says what the column was renamed to |
| b. Type changed | **Rule** | 100% / 0.001% | 100% / 0 | 52.9% | Exact, and the message shows the bad value |
| c. Date format switches | **Rule** | 100% / 0 | 100% / 0.001% | 100% | Exact. Tie on detection |
| d. Lat/long swapped | **Rule** | 100% / 0 | 100% / 0 | 70.0% | Exact. A fixed range is the easiest to explain |
| e. Exact copies | **Rule** | 100% / 0 | 100% / 0 | 98.0% | Exact. Tie on detection |
| f. Near copies | **Statistical** | 100% / 4.0% | 95.8% / 0 | 62.0% | Quiet on ordinary days. Costs 4 points of detection |
| g. Blanks in one agency | **Statistical** | 100% / 0.4% | 100% / 2.9% | 54.0% | Each agency has its own normal. Most of what it flagged was real |
| h. Closed before created | **Rule** | 100% / 0.098% | 94.9% / 0.066% | 92.0% | Statistics had learned some impossible dates as normal |
| i. ZIP against borough | **Rule** | 99.2% / 0.001% | 99.8% / 0.002% | 68.0% | Within a point of statistics, and simpler. The valid pairs are learned from data |
| j. Type against descriptor | **Rule** | 97.1% / 0.001% | 97.1% / 0.003% | 32.0% | Same detection, fewer flags |
| k. Status against text | **Hybrid** | 49.7% / 0.5% | 48.0% / 1.9% | 56.0% | Together: 97.9% caught, 0.016% flagged, on fresh days. Statistics skip normal pairs, the LLM reads, a rule decides |
| l. Personal data | **Statistical** | 60.1% / 0.007% | 100% / 0.015% | 98.0% | Also keeps new names and numbers away from the LLM |

| | Rules | Statistics | LLM |
|---|---|---|---|
| Cost per million rows | under $0.001 | under $0.001 | $104 |
| Same input, same answer? | Always | Always, for the same learned "normal" | Not guaranteed. Saved replies make our runs repeatable |
| Can we explain an alert? | Fully: one line in a settings file | Yes: today's number against the usual one | Only its own words |
| Upkeep | People add rules and limits | Must be relearned, and can learn a fault as normal | Prompt and model changes need retesting |

## What we expected and got wrong

- **Names in text (l):** we expected the LLM to win. Statistics caught all of them at almost no cost.
- **Status against text (k):** we expected known phrases to be enough. The rule caught 99% of practice sentences and 50% of new ones.
- **ZIP against borough (i):** a rule looks obvious, but Marble Hill shows that the list of valid pairs must be learned from data.
