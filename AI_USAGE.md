# How AI was used

## Tools

| Tool | Used for |
|---|---|
| **Claude Code** (Anthropic) | Planning, writing almost all of the code, tests and first drafts of these documents, running the measurements, and explaining each part to me |
| **Gemini 3.1 Flash-Lite** (free tier) | Inside the project: reading tax messages, version 2's tax answers, writing version 3's code, reviewing data samples |
| **Gemini 3.5 Flash-Lite** (free tier) | Inside the project: the final pipeline's one question, "is this work finished?" |

The official income-tax calculator was filled in by a browser script that Claude wrote. It read every field back after typing.
Reported costs use Google's paid prices, although we used the free tier. The measurements sent only public data and made-up people.

<!-- TO COMPLETE BY ME BEFORE SUBMITTING: what I did and decided myself, in my own words. -->

## One place where the AI was wrong, and how it was caught

**The answer key for planted mistakes was wrong, and all tests passed.**

To test the checkers, we plant mistakes and record where. For "ZIP does not match the borough", Claude's code picked a ZIP from another
borough's rows. But it picked from the table it was already changing, so it sometimes picked up a ZIP it had just planted. **75 of
3,616 planted "mistakes" (2%) were in fact correct pairs.** A good checker would have been marked wrong for staying quiet.

- **How it was caught:** we compared every planted pair with the whole year of real data.
- **Fix:** pick from an untouched copy, and add a test that no planted pair exists in the real batch.
- **Lesson:** test the answer key as hard as the code.

## Other times the AI was wrong

| What happened | How it was caught |
|---|---|
| The injector "renamed" `status` to `status`, so nothing was planted | Rules and statistics both missed the same batch, which should be impossible |
| Claude said our tax rounding was wrong. It had read "Total Tax" on the official calculator, not the payable amount | Reading the page again, line by line |
| Gemini was told to fix only version 3's explanation. It also broke the tax in 50 of 221 cases, with no error | The test suite |
| Claude's rule for *k* caught 99% of practice sentences but 50% of new ones | Keeping separate sentences for the final test |
| Claude first tested the pipeline on the same days used to choose its parts | Reviewing the method. Retested on 12 other days |
| Claude started worker processes in a way that can freeze | A warning in the test output |

## A choice about limits

We reached Gemini's free daily limit. We did not use a second key to get around it, because Google's terms do not allow that. We used
smaller samples and stated their size.
