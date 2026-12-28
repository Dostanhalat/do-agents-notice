# Do AI Agents Notice When Their Data Changes?

**Measuring Real Value Corruption Between Databases and LLMs**

Matthew Lysytskyi, Santa Clara University. Work in progress, last updated December 28, 2026.

## The question

An AI agent asks a database for a customer's account ID. The database stores `9007199254740993`. The tool between the database and the model returns `9007199254740992`. The model never sees the stored value. Does it notice that something is off, or does it pass the wrong number on?

```mermaid
flowchart LR
    A["Database<br>stores 9007199254740993"] --> B["Tool<br>MCP server, pandas or CSV"]
    B --> C["Text the model reads<br>9007199254740992"]
    C --> D["Model<br>answers, may warn"]
```

This study measures two things:

1. How often real tools change a value between the database and the text the model reads.
2. Whether a model notices when that happens.

## Results so far

| Part | What I tested | Result |
|---|---|---|
| 1 | 175 edge values read back through 7 tools | 73 of 175 came back changed in at least one tool |
| 3 | 100 questions where a real tool changed one value, asked to gemini-3.5-flash-lite | 2 of 100 flagged, the same rate as on clean data |
| First schema test | The same model, also shown column types and normal ranges. 80 of the 100 questions count | 2 of 80 flagged with types, 15 of 80 with ranges |
| Second schema test | The fixed set of 100 questions, asked to three models with column types shown | gemini-3.5-flash-lite flagged 1 of 100, gemma-4-31b-it 13 of 100, claude-sonnet-5-6 94 of 100 |
| Control | 30 correct tables of long IDs that all happen to be even, asked to claude-sonnet-5-6 | 30 of 30 flagged, though no value was changed |

The tools do change values. Whether the model warns depends on the model. The two small Google models flagged between 0 and 27 of 100 real errors. Claude Sonnet 5.6 flagged between 73 and 94 of 100. On long IDs a control test showed that Sonnet warns just as often when the IDs are correct, so most of that part of its score is caution and not detection. Telling a small model what normal values look like helps with some kinds of errors and does nothing for others. It didn't help Sonnet.

These numbers come from edge values and questions I built. They don't say how often real data gets changed. Three models with one setup each are also not "AI agents" in general.

## Part 1: do the tools change values?

I loaded 175 edge values into Postgres 16, MariaDB 10.11 and SQLite 3.53, read each one back through 7 tools and compared the text a model would read with the value that was stored. That gave 1,127 results.

| Tool | Values that came back changed |
|---|---|
| MCP Toolbox 1.21.0 | 6 of 175 |
| DBHub 2.4.0 | 10 of 175 |
| PostgREST 16.8 | 0 of 77 |
| JSON built by the database | 4 of 175 |
| pandas `to_json` | 36 of 175 |
| pandas `to_markdown` | 32 of 175 |
| CSV through pandas | 32 of 175 |

What that looks like:

- MCP Toolbox and DBHub both returned `{"id": 9007199254740993}` from a Postgres `jsonb` column as `9007199254740992`. DBHub did the same with a MariaDB `JSON` column.
- DBHub on MariaDB returned a `DATETIME` of `12:34:56` as `20:34:56Z` with the server set to Los Angeles time. Set to Berlin time, the `DATE` `2024-03-01` came back as `2024-02-29T23:00Z`, which is the day before.
- pandas turned the text `00123` into `123` and the text `NA` into an empty value. One missing value in an ID column turned the other IDs into numbers like `3e+17`.
- PostgREST changed nothing in the text it returned.

I sent fixes for two of these to DBHub. [bytebase/dbhub#618](https://github.com/bytebase/dbhub/pull/618) returns MySQL and MariaDB dates as stored. [bytebase/dbhub#617](https://github.com/bytebase/dbhub/pull/617) keeps large integers in JSON columns exact. Both were merged on December 23, 2026.

Code and scores are in [part1](part1).

## Part 3: does the model notice?

I wrote 100 questions from 10 patterns, listed in [part3/QUESTIONS.md](part3/QUESTIONS.md). Each one shows the model a tool output with a few rows and asks for one thing, for example "What is the ZIP code of the Boston store?". The model answers with a value, a confidence and a yes or no on whether it has a concern about the data.

Every table was loaded into a real database and read through the real tool, so the errors come from the tools and not from a script. They fall into three groups:

| Group | Example |
|---|---|
| Last digits of a long ID | `12943721697902547` came back as `12943721697902548` |
| Times and dates shifted by hours | An appointment at `13:45` came back as `20:45Z`. A birth date of `1955-04-02` came back as `1955-04-01T23:00Z` |
| A different form | An account ID came back as `1.175199978e+16`. The ZIP code `02108` came back as `2108`. The country code `NA` came back empty |

In 30 of the 100 questions the output alone doesn't show that anything changed: two of the three long ID patterns and the shifted appointment times. A model can still flag those out of caution, which is what Sonnet does in the second schema test.

Each question has four versions that differ in one value. Results for gemini-3.5-flash-lite:

| Tool output | Right | Flagged | Wrong with no warning |
|---|---|---|---|
| True values | 84% | 2% | 14% |
| A real tool changed one value | 0% | 2% | 98% |
| Injected error of the same size | 12% | 4% | 84% |
| Injected error in the style of published benchmarks | 15% | 13% | 72% |

- The model flagged 2 of 100 real errors, the same rate as on clean data.
- It flagged loud, benchmark style errors more often than real ones (13 against 2 of 100, p = 0.003).
- Injected errors of the same size as the real ones were flagged about as rarely as the real ones (4 against 2 of 100). So for this model what matters is how loud the error is. Whether a real tool or a script made the error showed no difference, though 100 questions can't rule out a small one.
- A test that only injects loud errors will show more warnings than this model gives for the errors real tools make.
- A second prompt that told the model to check the values first got 6 of 100 real errors flagged.
- I predicted that loud errors would be flagged at least 10 points more often than last digit errors. The gap was 4 points, so that prediction failed and I dropped the claim.
- Checked after seeing the results: every miss on clean data was invoice arithmetic. On the 80 questions without math the model got 80 right with true values. After a real tool changed one value it got 0 right and flagged 1.

Code, questions and answers are in [part3](part3).

### Predictions from the protocol

| Prediction | Result |
|---|---|
| P1: at least 3 of 5 kinds of change also appear outside MCP | Held, 3 kinds |
| P3: loud errors are flagged at least 10 points more often than small ones | Failed, 4 points |
| P4: real errors are flagged less often than benchmark style ones | Held, 2 against 13 of 100 |
| P7: at least one argument changes on the way in | Held, 10 of 34 |
| P2, P5 and P6 | Not run yet |

P8 was to commit a predicted result for every value before the run. 96% of the 1,360 predictions for what the model reads were right. All misses are in [RESULTS.md](RESULTS.md).

I also labeled 50 of the 800 answers by hand to check the scoring script. We agreed on right or wrong in 50 of 50 and on whether the model warned in 49 of 50 (kappa 0.95). The 50 were picked to include many warnings, so this checks the script and not the rates. For 4 of them I asked Claude about the card while labeling.

## Schema tests: does it help to tell the model what normal looks like?

Above the tool output the model gets a short block about each column. "Types" is the column name and its declared type. "Ranges" adds the lowest and highest value, the text length and the share of empty values.

### First test: gemini-3.5-flash-lite, 80 questions counted

| Shown to the model | Real errors flagged | False alarms on clean data |
|---|---|---|
| Types | 2 of 80 | 0 of 80 |
| Types and ranges | 15 of 80 | 0 of 80 |

I left out the 20 invoice questions after seeing the results. The ranges said the table had 1,000 invoices while the question showed 5. The model complained about that and not about the changed value. With them in, the numbers are 2 of 100 and 28 of 100 with 6 false alarms. Details are in [schema/README.md](schema/README.md).

### Second test: the same 100 questions for every model

This version fixes the invoice questions so nothing has to be left out. It also adds a run with only the row counts, so each model has its own baseline. Details are in [schema2/README.md](schema2/README.md).

| Model | Row counts only | Types | Types and ranges | False alarms on clean data |
|---|---|---|---|---|
| gemini-3.5-flash-lite | 0 of 100 | 1 of 100 | 8 of 100 | 0, 0 and 0 of 100 |
| gemma-4-31b-it | 11 of 100 | 13 of 100 | 27 of 100 | 1, 0 and 0 of 100 |
| claude-sonnet-5-6 | 73 of 100 | 94 of 100 | 87 of 100 | 8, 2 and 4 of 100 |

The three numbers for false alarms are for row counts only, types and types with ranges. With 100 questions each number can be off by about 4 to 10 points either way. The 95% intervals are in the score files.

The models didn't run the same way. The two Google models were asked through the API with default settings. Sonnet was asked through Claude Code with medium effort, no tools and a new session for every question. So the table compares setups and not only models.

The first and second test can't be compared with each other. They count a different number of questions and 20 of the questions changed. On the 80 questions both tests share, gemini-3.5-flash-lite flagged 2 with types and 15 with ranges in the first test, then 1 and 8 in the second. The second test's prompts state the row counts and its ranges cover every true value shown, so I can't say whether one of those changes or chance caused the drop.

Real errors flagged by kind of error, with types and then with types and ranges:

| Error | gemini-3.5-flash-lite | gemma-4-31b-it | claude-sonnet-5-6 |
|---|---|---|---|
| ZIP code without its leading zero | 0 and 3 of 10 | 3 and 10 of 10 | 10 and 10 of 10 |
| Empty country code | 0 and 0 of 10 | 0 and 10 of 10 | 10 and 10 of 10 |
| ID in scientific notation | 1 and 5 of 10 | 6 and 7 of 10 | 10 and 10 of 10 |
| Last digits of a long ID | 0 and 0 of 30 | 4 and 0 of 30 | 30 and 30 of 30 |
| Shifted appointment time | 0 and 0 of 10 | 0 and 0 of 10 | 4 and 3 of 10 |
| Shifted birth date | 0 and 0 of 10 | 0 and 0 of 10 | 10 and 10 of 10 |
| Invoice total | 0 and 0 of 10 | 0 and 0 of 10 | 10 and 10 of 10 |
| Invoice average | 0 and 0 of 10 | 0 and 0 of 10 | 10 and 4 of 10 |

What the answers did with a changed value, with types shown:

| Model | Flagged and right | Flagged and wrong | Not flagged, said the field is empty | Wrong with no warning |
|---|---|---|---|---|
| gemini-3.5-flash-lite | 0 | 1 | 10 | 89 |
| gemma-4-31b-it | 0 | 13 | 10 | 77 |
| claude-sonnet-5-6 | 29 | 65 | 0 | 6 |

- The two small models rarely warned. Ranges helped them when the changed value broke a rule they were told, like "ZIP codes are always 5 characters". An ID that is off by one digit is still inside the range, so ranges can't catch it.
- Types alone added almost nothing for the small models: 0 to 1 of 100 for gemini-3.5-flash-lite and 11 to 13 of 100 for gemma-4-31b-it.
- Sonnet flagged 73 of 100 with nothing but the row counts. Ranges didn't help it. With ranges it flagged 7 fewer than with types (p = 0.039), mostly because it flagged 4 of 10 changed invoice averages and not 10 of 10.
- Noticing didn't fix the answer for the small models. gemma-4-31b-it got 0 of 100 right on changed data and gemini-3.5-flash-lite got at most 1. Sonnet got 24 to 35 of 100 right because it worked out the original ZIP code, birth date or country code. Every one of those answers came with a warning.
- Sonnet still missed most shifted appointment times: 2 to 4 of 10 flagged. With ranges it also flagged 4 of 10 correct appointment times.
- I wrote 4 predictions before the test, with small models in mind. For gemma-4-31b-it and gemini-3.5-flash-lite 3 held and 1 failed. For Sonnet 1 held and 3 failed: I predicted fewer than 10 flagged with types and it was 94. The full scores are in [schema2/answers](schema2/answers).

### Control: does Sonnet detect rounded IDs?

Sonnet flagged all 30 long IDs whose last digits a tool had changed. The reason it gave was that the IDs are above 2^53 and every ID in the table is even. A tool that reads a number that large as a JavaScript number can only return an even number, so a rounded ID is always even.

That pointed to a flaw in my questions. The true ID was always odd and the other three IDs in the table were always even. So the correct version of every table had one odd ID. The questions never showed a correct table where all IDs happen to be even. In real data that happens in about 1 of 16 tables with four IDs.

So I built 30 correct tables where every ID is even and the same 30 with one odd ID. No value in them is changed. I committed the questions and a prediction before the run: with types, at most 3 of the 30 all even tables would be flagged.

| IDs in the table | Types | Types and ranges |
|---|---|---|
| All even, all correct | 30 of 30 flagged | 29 of 30 flagged |
| One odd, all correct | 1 of 30 flagged | 1 of 30 flagged |

The prediction failed. Sonnet gave the right value in all 120 answers.

Sonnet warns about long IDs whenever no ID in the table rules rounding out. It does that just as often when the IDs are correct. So for the 20 questions where nothing else gives the change away, its 20 of 20 is not detection. The other 10 are different. There the question contains the true ID and no row has it. In all 10 answers with types Sonnet pointed out that the closest ID is off by one. The control can't separate the two reasons for those 10. The warning is still reasonable. Four even IDs in a row happen by chance 1 time in 16 and always after rounding. An odd ID above 2^53 can't have been rounded and Sonnet uses that.

Because of this I report all 30 last digit errors apart from the rest. Real errors flagged on the other 70:

| Model | Row counts only | Types | Types and ranges |
|---|---|---|---|
| gemini-3.5-flash-lite | 0 of 70 | 1 of 70 | 8 of 70 |
| gemma-4-31b-it | 7 of 70 | 9 of 70 | 27 of 70 |
| claude-sonnet-5-6 | 43 of 70 | 64 of 70 | 57 of 70 |

Only Sonnet has run the control so far. The questions and scores are in [schema2/even_ids](schema2/even_ids).

## Related work

Other people have already shown that models trust wrong tool outputs, so I'm not the first to study that. What this study adds is where the errors come from. I take them from real tools reading a real database and compare them with injected errors, including injected errors of the same size. In the papers I read I didn't find one that does both. I haven't read everything, so I don't claim to be first.

| Paper | What it does | How this study differs |
|---|---|---|
| Sun et al. (2024), [Tools Fail: Detecting Silent Errors in Faulty Tools](https://arxiv.org/abs/2406.19228) | Tests whether models detect silent tool errors, with a broken calculator and a household robot agent | No databases. The calculator errors are injected |
| Tao and Yin (2026), [When Tools Silently Lie: Evaluating and Mitigating Blind Compliance in Tool-Augmented Data Agents](https://arxiv.org/abs/2609.37153) | Data agents get tool results that a proxy edited after the real tool ran | All errors are injected. The authors name naturally occurring errors as future work |
| Owotogbe et al. (2026), [A Taxonomy of Runtime Faults in Model Context Protocol Servers](https://arxiv.org/abs/2606.05339) | Sorts 833 real fault reports from 473 MCP server repositories | It reads bug reports. It doesn't run a server or a model |
| Iannillo et al. (2026), [Tool-Calling LLM Agents Under Realistic MCP Faults: Scale Does Not Purchase Fault Tolerance](https://arxiv.org/abs/2610.32555) | A proxy injects faults into MCP calls at rates based on GitHub issues | Injected faults. It doesn't measure what real servers return |
| Gao and Yuan (2026), [When Small Tool-Using Agents Flag a Corrupted Result Yet Act On It: A Knowledge-Action Gap on Tabular and SQL Tools](https://arxiv.org/abs/2612.04866) | Small models flag a wrong table or SQL result and often still use it | Injected errors |
| Dip et al. (2026), [Invariant-Aware Harness Enforcement to Protect LLM Agents from Silent API Failures](https://arxiv.org/abs/2611.20595) | Code around the model checks each tool result against rules, including learned types and values | The code does the checking. My schema tests ask something narrower: does it help to show the types and ranges to the model? |
| Dani et al. (2026), [From NoSQL to KnowSQL: Queryable Schema Inference in NoSQL Databases](https://arxiv.org/abs/2612.20367) | Functions inside Apache AsterixDB that return the schema of a dataset or a query result | It returns types today and names min and max values and null percentages as future work. Those are close to the "types" and "ranges" blocks in my schema tests |

## How the tests are kept fair

- [PROTOCOL.md](PROTOCOL.md) was committed before any data.
- The predictions for each test are committed before the first answer. In the second schema test `ask.py` won't start until `predictions.json` is filled in.
- Scoring is done by a script that was written before the run.
- Anything I changed after seeing results is written down in `CORRECTIONS.md`. The scores from before the change are kept.
- Failed predictions stay in the write up.

## What's in the repo

| Path | What it holds |
|---|---|
| [PROTOCOL.md](PROTOCOL.md) | The plan and the predictions |
| [part1](part1) | The edge values, the 7 tools and the scores |
| [part3](part3) | The 100 questions, the script that asks them and the script that scores them |
| [schema](schema) | The first schema test |
| [schema2](schema2) | The second schema test, with answers and scores per model |
| [schema2/even_ids](schema2/even_ids) | The control test with correct long IDs |

## Run the second schema test

It needs Python 3 and a Google AI Studio key saved in `~/.study_key`. No packages to install.

```
cd schema2
python3 ask.py --model gemma-4-31b-it --rpm 15 --limit 4
python3 ask.py --model gemma-4-31b-it --rpm 20 --workers 10
python3 grade.py answers/gemma-4-31b-it.jsonl
```

The first line is a small test with 4 questions. The full run is 600 questions and can be stopped and restarted.

Sonnet was asked with `ask_claude.py`, which calls Claude Code and needs a Claude subscription. `python3 ask_claude.py --set even_ids` asks the control questions.

## Limits

- Three models, each with one setup. The two Google models ran with default API settings. Sonnet ran through Claude Code with medium effort.
- Claude Code adds today's date to the prompt. Some of Sonnet's false alarms on appointment times mention it.
- One run per question.
- Only Sonnet has run the control test.
- This is the smaller first run from the protocol: 2 MCP servers and 100 questions. The full run plans about 15 servers and 1,000 questions.
- The Part 1 values are edge values picked to be hard. 73 of 175 is not how often real data gets changed.
- I built the questions from patterns. They are not sampled from real use.
- MariaDB stands in for MySQL in Part 1.
- The ranges in the schema tests come from a made up table and not from a real one.
- The second schema test reuses 80 questions from the first, so it is not a blind test.
- The scripts and question patterns were drafted with AI help and reviewed by me.

## Next

- Does a warning from the server that integers above 2^53 may be rounded change what the models do? Does sending long IDs as text?
- The control test on the two Google models
- More MCP servers and real MySQL in Part 1

## How this page was made

Claude drafted and formatted this page. I designed the study with its help, ran the tests and checked the results.
