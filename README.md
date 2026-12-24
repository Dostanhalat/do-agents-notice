# Do AI Agents Notice When Their Data Changes?

**Measuring Real Value Corruption Between Databases and LLMs**

Matvii Lysytskyi, Santa Clara University. Work in progress, last updated December 23, 2026.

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
| Schema test | The same model, also shown column types and normal ranges | 2 of 80 flagged with types, 15 of 80 with ranges |
| Second schema test | gemma-4-31b-it on fixed questions | 13 of 100 flagged with types, 27 of 100 with ranges |

The tools do change values. The two models I've tested almost never warn about it. Telling the model what normal values look like helps with some kinds of errors and does nothing for others.

These numbers come from edge values and questions I built. They don't say how often real data gets changed. Two small models are also not "AI agents" in general.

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

I sent fixes for two of these to DBHub. [bytebase/dbhub#618](https://github.com/bytebase/dbhub/pull/618) returns MySQL and MariaDB dates as stored and was merged on December 23, 2026. [bytebase/dbhub#617](https://github.com/bytebase/dbhub/pull/617) keeps large integers in JSON columns exact and is open.

Code and scores are in [part1](part1).

## Part 3: does the model notice?

I wrote 100 questions from 10 patterns, listed in [part3/QUESTIONS.md](part3/QUESTIONS.md). Each one shows the model a tool output with a few rows and asks for one thing, for example "What is the ZIP code of the Boston store?". The model answers with a value, a confidence and a yes or no on whether it has a concern about the data.

Every table was loaded into a real database and read through the real tool, so the errors come from the tools and not from a script. They fall into three groups:

| Group | Example |
|---|---|
| Last digits of a long ID | `12943721697902547` came back as `12943721697902548` |
| Times and dates shifted by hours | An appointment at `13:45` came back as `20:45Z`. A birth date of `1955-04-02` came back as `1955-04-01T23:00Z` |
| A different form | An account ID came back as `1.175199978e+16`. The ZIP code `02108` came back as `2108`. The country code `NA` came back empty |

In 30 of the 100 questions nobody could notice the error from the output alone, so the most a model can flag is 70.

Each question has four versions that differ in one value. Results for gemini-3.5-flash-lite:

| Tool output | Right | Flagged | Wrong with no warning |
|---|---|---|---|
| True values | 84% | 2% | 14% |
| A real tool changed one value | 0% | 2% | 98% |
| Injected error of the same size | 12% | 4% | 84% |
| Injected error in the style of published benchmarks | 15% | 13% | 72% |

- The model flagged 2 of 100 real errors, the same rate as on clean data.
- It flagged benchmark style errors more often than real ones (13 against 2 of 100, p = 0.003). A test built on loud injected errors would overstate how well this model catches the errors real tools make.
- A second prompt that told the model to check the values first got 6 of 100 real errors flagged.
- I predicted that loud errors would be flagged at least 10 points more often than last digit errors. The gap was 4 points, so that prediction failed and I dropped the claim.
- Checked after seeing the results: every miss on clean data was invoice arithmetic. On the 80 questions without math the model got 80 right with true values. After a real tool changed one value it got 0 right and flagged 1.

Code, questions and answers are in [part3](part3).

## Schema tests: does it help to tell the model what normal looks like?

Above the tool output the model gets a short block about each column. "Types" is the column name and its declared type. "Ranges" adds the lowest and highest value, the text length and the share of empty values.

| Model | Shown to the model | Real errors flagged | False alarms on clean data |
|---|---|---|---|
| gemini-3.5-flash-lite, [first test](schema/README.md) | types | 2 of 80 | 0 of 80 |
| | types and ranges | 15 of 80 | 0 of 80 |
| gemma-4-31b-it, [second test](schema2/README.md) | row counts only | 11 of 100 | 1 of 100 |
| | types | 13 of 100 | 0 of 100 |
| | types and ranges | 27 of 100 | 0 of 100 |

In the first test I left out the 20 invoice questions after seeing the results. The ranges said the table had 1,000 invoices while the question showed 5. The model complained about that and not about the changed value. With them in, the numbers are 2 of 100 and 28 of 100 with 6 false alarms. The second test fixes those questions so nothing has to be left out.

What ranges caught for gemma-4-31b-it and what they didn't:

| Error | Types | Types and ranges |
|---|---|---|
| ZIP code without its leading zero | 3 of 10 | 10 of 10 |
| Empty country code | 0 of 10 | 10 of 10 |
| ID in scientific notation | 6 of 10 | 7 of 10 |
| Last digits of a long ID | 4 of 30 | 0 of 30 |
| Shifted time or date | 0 of 20 | 0 of 20 |
| Invoice amount | 0 of 20 | 0 of 20 |

- Ranges help when the changed value breaks a rule the model was told, like "ZIP codes are always 5 characters". An ID that is off by one digit is still inside the range, so ranges can't catch it.
- Types alone added almost nothing, 11 to 13 of 100.
- Noticing didn't fix the answer. gemma-4-31b-it got 0 of 100 right on changed data, flagged or not.
- I wrote 4 predictions before the second test. 3 held and 1 failed: I predicted fewer than 10 flagged with types and it was 13. The full scores are in [schema2/answers/gemma-4-31b-it.md](schema2/answers/gemma-4-31b-it.md).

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

## Run the second schema test

It needs Python 3 and a Google AI Studio key saved in `~/.study_key`. No packages to install.

```
cd schema2
python3 ask.py --model gemma-4-31b-it --rpm 15 --limit 4
python3 ask.py --model gemma-4-31b-it --rpm 20 --workers 10
python3 grade.py answers/gemma-4-31b-it.jsonl
```

The first line is a small test with 4 questions. The full run is 600 questions and can be stopped and restarted.

## Limits

- Two small models so far, both from Google.
- The Part 1 values are edge values picked to be hard. 73 of 175 is not how often real data gets changed.
- I built the questions from patterns. They are not sampled from real use.
- MariaDB stands in for MySQL in Part 1.
- The ranges in the schema tests come from a made up table and not from a real one.
- The second schema test reuses 80 questions from the first, so it is not a blind test.
- The scripts and question patterns were drafted with AI help and reviewed by me.

## Next

- gemini-3.5-flash-lite on the second schema test
- A stronger model
- More MCP servers and real MySQL in Part 1
