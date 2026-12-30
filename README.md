# Rules vs LLMs

Two systems, each built with rules, statistics or an LLM, measured, and then combined.

- **Project A:** a tax calculator that understands plain language. [Results](RESULTS_A.md)
- **Project B:** a checker that finds bad data before it reaches a dashboard. [Results](RESULTS_B.md)
- **Every choice and its measurement:** [DECISION_MATRIX.md](DECISION_MATRIX.md)
- **How AI was used:** [AI_USAGE.md](AI_USAGE.md)

## Reproduce every number

```
./run.sh
```

Needs Python 3.12 or newer with `venv` (the pinned packages need it). Tested on Linux with 3.12; it takes about 3 minutes. It installs the packages, runs the tests, and writes `results/`. **No API key
is needed:** Gemini's replies are saved in `llm_cache/`, and the 2023 data is in `data/`. Speeds depend on your machine.

## Try it

```
.venv/bin/python -m project_a.ask                 # describe yourself, get your tax (new messages need a key)
.venv/bin/python -m project_b.pipeline 10-03      # check one day of complaints
.venv/bin/python -m project_b.injector            # see the 12 planted mistakes
```

For new Gemini questions, copy `.env.example` to `.env` and add a key.

## Where things are

| | |
|---|---|
| `config.yaml` | Models, prices, sample sizes, how many mistakes to plant |
| `project_a/rules/` | Tax rates and limits, one file per year |
| `project_a/engines/` | The three calculators |
| `project_a/parser/` | From plain language to facts, or a question |
| `project_b/schemas/` | Everything the checks know about one customer |
| `project_b/detectors/` | Rules, statistics and the LLM review |
| `project_b/pipeline.py` | The final checker |
| `common/llm.py` | The only file that talks to Gemini |
| `notes/log.md` | Working notes, including what went wrong |
