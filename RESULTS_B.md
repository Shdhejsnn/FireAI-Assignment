# Project B: finding bad data before it reaches a dashboard

## 1. Real problems in the 2023 data

New York City's 311 complaints for 2023: **3,224,723 rows**, 17 columns. Counts come from
`project_b/profile_raw.py` and are saved, with one example row each, in `results/project_b_profile.json`.
Causes marked "likely" are our reading of the pattern; the city has not confirmed them.

| Problem | Rows | Where, and an example |
|---|---|---|
| Closed before it was created | 4,313 | 3,837 are DOT, almost all street lights. Likely repaired first and typed in later. All 104 NYPD rows were created on 5 November, when the clocks went back an hour |
| Created and closed in the same second | 62,611 | Mostly DOHMH (30,942), DOB and DOT. Makes "average time to close" look too good |
| Status "Closed" but no closed date | 20,251 | 20,137 are DHS. The share of blank dates went from 0% (January to May) to 72% in July |
| Has a closed date but status is not "Closed" | 6,876 | Mostly DOT (3,935) and DOB (1,482) |
| Exact copies, apart from the key | 20,171 | 18,239 are HPD. The key is different, so a check for repeated keys finds none of them |
| Same place and problem within 5 minutes | 113,229 | Suspects only: two neighbours can report the same party |
| Borough "Unspecified" | 5,994 | 2,428 on one day, 15 September. That day's rows have no address either, so likely a failed address lookup |
| ZIP usually in another borough | 1,614 | 1,584 are ZIP 10463 in Manhattan. **These are correct:** that is Marble Hill |
| No map location | 48,579 | Mostly DOT (26,635) |
| Closed, but the text says "still open" | 69,289 | All HPD. Usually "a duplicate... the original complaint is still open", so odd but intended |
| Not closed, but the text says repaired or closed | 423 | 401 are DOT: "inspected this complaint and repaired the problem" |
| Closed with no resolution text | 33,532 | Mostly DSNY (18,191) and HPD (10,698) |
| Garbled characters | 136,147 | "Transportationâ€™s" instead of "Transportation's". It is already garbled in the city's own data feed |
| Phone or email in the text | 109,223 | From 97 standard texts. They look like office contacts, such as 212-639-9675, not private people |
| Same complaint type spelled two ways | 13,612 | HPD used "Water Leak" as well as "WATER LEAK" from August to October. A dashboard counts them separately |

### What this changes in our design

1. **A correct rule can still raise a false alarm.** A ZIP rule must know about Marble Hill, and a phone-number rule
   must know the city's own office numbers.
2. **Unusual is not always wrong.** 29 September had 17,962 complaints, twice the normal day. Most of the extra ones are
   sewers and water leaks: the city flooded that day.
3. **Text can be checked cheaply.** The 3.2 million rows contain only 793 different resolution texts, so a model can
   judge each text once.
4. **The raw data is not clean.** False alarms must be measured with care, because some alerts on "clean" data are real.

## 2. The test

- **Learn on January to June, test on July to December.** Test days: 12, evenly spaced, 115,462 rows.
- **Planted rate:** 2% of rows. *a* and *b* change a whole column, *c* the last 40% of a batch, *g* 60% of one agency.
- **Unseen sentences.** The texts planted for *k* and *l* are different from those we wrote the checks with.
- **Rules and statistics** checked every row. **Gemini** saw samples of 40 rows with 10 planted (all 40 for most of *a* and
  *b*): 5 samples per problem, plus 13 samples with nothing planted. Its samples hold more mistakes than real life, and its
  numbers are rough: about 50 rows per problem means at least 14 points either way.
- No check was changed after we saw these scores.

## 3. Scores

**Caught**: share of planted rows found. **Flagged**: share of rows flagged for that problem in untouched data.

| | Problem | Rules caught | flagged | Statistics caught | flagged | Gemini caught | flagged |
|---|---|---|---|---|---|---|---|
| a | Column renamed or missing | 100% | 0 | 100% | 0 | 60.0% | 0 |
| b | Type changed | 100% | 0.001% | 100% | 0 | 52.9% | 0 |
| c | Date format switches partway | 100% | 0 | 100% | 0.001% | 100% | 0 |
| d | Latitude and longitude swapped | 100% | 0 | 100% | 0 | 70.0% | 0 |
| e | Exact copies | 100% | 0 | 100% | 0 | 98.0% | 0 |
| f | Near copies | 100% | 4.0% | 95.8% | 0 | 62.0% | 0 |
| g | Sudden blanks in one agency | 100% | 0.4% | 100% | 2.9% | 54.0% | 2.5% |
| h | Closed before created | 100% | 0.098% | 94.9% | 0.066% | 92.0% | 0.2% |
| i | ZIP against borough | 99.2% | 0.001% | 99.8% | 0.002% | 68.0% | 0.2% |
| j | Type against descriptor | 97.1% | 0.001% | 97.1% | 0.003% | 32.0% | 0 |
| k | Status against text | 49.7% | 0.5% | 48.0% | 1.9% | 56.0% | 0.4% |
| l | Personal data in text | 60.1% | 0.007% | 100% | 0.015% | 98.0% | 0 |

| | Rules | Statistics | Gemini |
|---|---|---|---|
| Cost per million rows | $0.0004 | $0.0005 | **$104** |
| Rows per second on a laptop | about 140,000 | about 100,000 | about 10 per request |
| Alert clarity | 4.7 of 5 | 4.5 of 5 | 4.2 of 5 |

Rules and statistics cost only computer time, priced at an assumed $0.20 an hour. Clarity gives one point each for naming
the column, giving a number or example, saying what is normal, saying what to do, and being right about most of its rows.

### Were the alerts on untouched data really false?

Raw data has real mistakes, so we read what was flagged and sorted it by cause. This is our judgement.

| Alert | Rows | Real? |
|---|---|---|
| Statistics, g | 3,395 | **Mostly real.** DHS closed dates went from 1% blank to about 70%. On 3 October, 44% of HPD rows had no resolution text; the usual share is about 0% |
| Rules, h | 113 | **Real.** Closed before created is impossible |
| Rules, f | 4,667 | **Mixed.** 1,271 are identical except for the key. Others may be neighbours or one person pressing Send twice |
| Rules, g | 423 | **False.** All are DHS ZIPs, which are always 20% to 30% blank or more |
| Rules, k | 597 | **Mostly false.** Standard wording such as "DHS will inspect". 3 are clearly real: "Pending" but "repaired the problem" |
| Statistics, k | 2,196 | **Mostly false.** 2,029 are one standard text about the transport department's website |
| Statistics, l | 17 | **False.** Office phone numbers and wording that first appeared after June |

### What we learned

1. **Rules win on anything that is always wrong** (a to e, h). They are free, exact and clear.
2. **Statistics win where "normal" differs** (g), and found two real failures that nobody planted.
3. **Statistics beat Gemini on names** (l), at almost no cost. Texts repeat, so a new capitalised word stands out. We
   expected Gemini to win here.
4. **Nobody is good at k.** All three catch about half. On practice sentences rules caught 99%, on unseen ones 50%: the
   rule had learned our words, not the meaning.
5. **Gemini is unreliable on whole tables.** It missed a missing column in 2 of 5 samples.

## 4. The final pipeline

```
batch -> [RULES]      b c d e h i j   every row
      -> [STATISTICS] a f g l         every row, compared with January to June
      -> [GEMINI]     k               only texts used in a new way, each text once
      -> alerts: what is wrong, which rows, what is normal, what to do next
```

| | Problem | Checked by | Caught | Flagged in untouched data | Why this choice |
|---|---|---|---|---|---|
| a | Column renamed or missing | Statistics | 100% | 0 | Ties with rules, and also says what the column was renamed to |
| b | Type changed | Rules | 100% | 0.001% | 100%, clear message |
| c | Date format switches partway | Rules | 100% | 0 | 100%, clear message |
| d | Latitude and longitude swapped | Rules | 100% | 0 | 100%, no false alarms |
| e | Exact copies | Rules | 100% | 0 | 100%, no false alarms |
| f | Near copies | Statistics | 95.8% | 0 | Rules catch 4 points more but flag 4% of ordinary rows |
| g | Sudden blanks in one agency | Statistics | 100% | 1.4% | Knows what is normal for each agency |
| h | Closed before created | Rules | 100% | 0.026% | 100%; statistics accepted some impossible dates as normal |
| i | ZIP against borough | Rules | 99.0% | 0.001% | Ties within a point, simpler to explain |
| j | Type against descriptor | Rules | 99.6% | 0.001% | Same score, fewer flags |
| k | Status against text | Statistics, then Gemini, then a rule | 97.9% | 0.016% | No single method passed 56% |
| l | Personal data in text | Statistics | 100% | 0.012% | 100%, against 98% for Gemini and 60% for rules |

| End to end | Pipeline | Gemini alone |
|---|---|---|
| Average caught over the 12 problems | **99.4%** | 70% |
| Cost per million rows | **$0.04** | $104 |
| Alerts on an ordinary day | 3.2 | not measured on full days |
| Rows per second | about 29,000, or 2,500 while waiting for Gemini | about 10 per request |

The winners were chosen from section 3, so the pipeline was tested on **12 other days** from July to December. The planted
sentences for k and l are the same ones as in section 3. "Gemini alone" is the average from section 3.

**How k works.** A text and a status that often appeared together in January to June are normal practice, so nothing is sent.
For a new combination, Gemini answers one small question: is the work finished, not finished, or unclear? A rule compares
the answer with the status. On 104,487 untouched rows this needed 10 requests for 58 texts, 0.4 US cents in total.

**Personal data is not sent to Gemini.** The check for l runs first, and rows it flags are held back.

**Limits.**
- The unfinished half of k rests on only 4 unseen sentences, all clearly worded. Real contradictions can be vaguer.
- "Normal practice" can hide a bad habit. "Closed" with "DHS will inspect the condition" is no longer flagged, because the
  city writes it every day. A person should read the list of normal combinations once.
- A name made only of words already in the texts, such as "Parks", would not stand out in l.
- We planted one kind of mistake at a time. A missing column also switches off the checks that need it, until it is fixed.
- About 1.5% of untouched rows are flagged, nearly all by g.

<!-- page break -->

## 5. Scale design: 50 million rows a day, 120 customers

**The split stays the same: rules and statistics on every row, the LLM only on text used in a new way. What changes is where
"normal" is stored, who approves it, and how alerts reach people.**

```
customer file -> stored untouched -> split by customer -> [RULES + STATISTICS] -> new text? -> [LLM] -> [RULE] -> alerts
                                                            ^          ^                          ^                   |
                                                      settings file  "normal" for            saved verdicts     hold / warn / log
                                                      per customer   each customer           per customer           |
                                                                       ^---------- people mark alerts right or wrong
```

### What the numbers say

| At 50 million rows a day | Measured here | Per day |
|---|---|---|
| Rules and statistics | about 29,000 rows a second on a laptop | about 30 minutes of one laptop's work, about $0.10 |
| LLM on every row | $104 per million rows | **about $5,200**, and about 58 days of waiting if requests ran one at a time |
| LLM on new texts only, as built | $0.04 per million rows | **about $2**, and less later, because each text is judged once |
| The same, if every row had its own text | $0.00007 per text | **about $3,600** |

The last line is the real risk. New York repeats a few hundred standard texts. A customer whose staff type freely does not, so
**the cost depends on how many different texts there are, not on how many rows.** Each customer therefore gets a daily LLM budget. Above it,
a random sample is judged and the alert says so.

### What we would change

| Today | At scale | Why |
|---|---|---|
| One settings file, written by hand | One file per customer, kept in git. Statistics draft it from a month of data and the LLM suggests which column means what. **A person approves it** | 120 schemas by hand is too slow, and an unapproved guess would be wrong every day |
| Column names in every check | Map each customer's columns to shared names first (`created`, `closed`, `place`) | One check then serves everyone. The checks already take their columns from settings |
| "Normal" learned once from six months | Relearned weekly per customer, saved with a version. **Days with an open alert are left out** | Otherwise a fault becomes "normal", as happened with street lights (h) |
| Only statistics watch blanks | Add a fixed limit per important column | Statistics go quiet about a fault that never ends |
| pandas on one machine | The same checks as jobs, one per customer and batch. The largest customers move to a SQL engine | An average customer sends about 420,000 rows, which is easy. One with 20 million may not fit in memory |
| Copies searched within a day | Keep a fingerprint of each row for 7 days | A file sent again tomorrow is missed today |
| Texts judged one group at a time | Requests run side by side, and verdicts are saved **per customer** | Waiting for the LLM is over 90% of our run time. Text from one customer must never reach another |
| Google's free tier | A paid contract that does not train on the data, or our own model | Customer text is private. The personal-data check still runs first |

### Alerts people will read

At today's rate of about 3 alerts per batch, 120 customers with one batch a day would mean **about 380 alerts a day**. That is too many, so:
- **Hold** the batch for faults that break a dashboard: a missing column, a changed type or date format, or many copies.
- **Warn** the data owner about the rest, and **log** single rows.
- **One alert per cause.** DHS closed dates raised an alert on nearly every test day. That should be one open issue, not one alert a day.
- **Right or wrong button.** The false-alarm rate per check and customer comes from real answers. A check that is often wrong
  is moved to "log" until it is fixed.

### How we know it still works

1. **Plant mistakes every night** in a copy of each customer's data, using the same injector. If a check stops catching them, we hear before the customer does.
2. **"Not checked" is not "fine".** If the LLM is down or over budget, *k* is reported as not checked. All other checks continue.
3. **Every alert stores** the settings version, the "normal" version and the LLM's verdict, so it can be explained months later.
4. **A new model or prompt** must score as well on the planted mistakes before it replaces the old one.

### What we would not do
- **Let the LLM read whole tables.** It missed a missing column in 2 of 5 samples, at about 2,500 times the price.
- **Fix data automatically.** The checker flags and a person or the sender corrects, because a wrong fix is harder to find than a wrong value.

**What would change our mind:** if most customers send free text, the LLM becomes the main cost, and a small model trained on its saved
verdicts would be the next thing to test. None of this section is built except the settings file, the injector and the pipeline.
