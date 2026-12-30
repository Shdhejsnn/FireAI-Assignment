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
