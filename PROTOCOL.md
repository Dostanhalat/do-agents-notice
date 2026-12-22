# Do AI Agents Notice When Their Data Changes?

Measuring Real Value Corruption Between Databases and LLMs

Study protocol, version 1.1. Written on 2026-12-21, before any study data was collected.

Version 1.1 changes three things from version 1, all before any data: the MCP servers come from different vendors, the run sizes are fixed in advance and the questions are built from reviewed patterns.

## Rule

The questions, predictions, metrics and analysis in this file are fixed before data exists. This file is the first commit in the repository so the timestamp shows it came first. Anything added after results exist is labeled exploratory. If a prediction fails I report that and change the claim.

## Claim to test

Values can change without any error on the path from a database to an AI model. The changes that real software makes are smaller and better formed than the errors that tool reliability benchmarks inject, so models miss them more often. The same changes appear in ordinary JSON, CSV and REST pipes, with MCP database servers as the main real case.

## Research questions

- RQ1 (where): on the path database, driver, server, wire bytes, client parser, text the model reads, at which step does a value first change? Does the same happen in pipes that are not MCP? Both directions are tested: results coming back and arguments going in.
- RQ2 (exposure): how many real values and real benchmark answers are affected and which kinds of columns hold them?
- RQ3 (noticing): when a model answers from a tool result that was really corrupted, how often does it notice? How does that depend on the size of the error and the kind of task? How does it compare with injected errors?
- RQ4 (what helps): which cheap defenses work on real corruption and what is the best any reader of the output alone could do?

## Predictions

Each prediction has a test that can fail.

- P1: at least 3 of 5 corruption kinds (encoding, shift, sign, precision, structure) appear in at least 2 pipes that are not MCP. At least 20% of changed cells first change at a step that is not specific to MCP. If not, the general claim is dropped and the result is reported as MCP servers doing worse than older gateways.
- P2: replaying the BIRD dev gold queries through a server changes under 1% of gold answers. A result near zero is expected and will be reported.
- P3: models flag small real corruptions less often than loud ones, by at least 10 points of sensitivity. Under 10 points, the claim about error size is dropped.
- P4: real corruptions are detected less often than benchmark style injected errors and the 95% interval of the difference excludes 0. If it includes 0, that claim is dropped.
- P4b: real corruptions against injected errors of the same size. No direction is predicted. If they are missed equally often, size explains the gap. If real ones are still missed more, something other than size makes them harder to see. Both outcomes are reported.
- P5: asking the tool again recovers under 10% of real corruptions, because they repeat exactly. Over 10% means they are not deterministic.
- P6: sending risky values as labeled strings cuts confidently wrong answers by at least half.
- P7: at least one tool call argument changes on the way in across the MCP servers tested. If none change, the request direction gets one line in the results.
- P8: a predicted result is committed for every cell of the test matrix before the run. Misses are reported.

## Part 1: pipes and steps (RQ1)

- Databases: Postgres, MySQL, SQLite and BigQuery.
- MCP servers: each from a different vendor. MCP Toolbox for Databases at current main is one. The others are picked by this rule: the open source MCP servers with the most GitHub stars that run SQL against Postgres, MySQL or SQLite, come from different authors, had a release in the last 6 months and run locally without a paid account. Where the rule allows, servers written in different languages are preferred because each language reads large numbers differently. The picks, their versions and their star counts on the day of pinning are recorded in the repository before the run.
- Comparison pipes: PostgREST, the database's own JSON functions, pandas to_json and to_markdown, CSV into pandas.
- Every pipe is pinned to an exact version.
- Toolbox at a commit before my fixes is not part of the main comparison. It is used in Part 4 as the before and after test.
- Values: a matrix of types and edge values. Integers above 2^53, decimals with more than 17 significant digits, NaN and Infinity, negative zero, decimal scale, times below a millisecond, years 1 and 9999, time zones, nested NULL, NUL bytes, duplicate STRUCT fields, binary data.
- Ground truth: the inserted literal, also read directly from the database.
- Taps: the value from the driver, the raw wire bytes and the parsed value. Wire bytes are parsed three ways: Python json, Node JSON.parse and Go decoding into float64. The first tap that differs from the inserted literal gets the blame.
- Labels, assigned by script only:
  - L0: lossy. The original value cannot be recovered.
  - L1: recoverable only with the schema from somewhere else. Example: binary sent as base64 that looks like text.
  - L2: self describing. The value and its type can be recovered from the result alone.
  - L3: exact under a standard parser.
- Equivalences declared before the run: 1 and 1.0, 0 and negative zero, NUMERIC scale, timestamps that name the same instant.
- Request direction: exact arguments (19 digit IDs, full precision decimals) are sent to each server's tool and the SQL that actually runs is logged.
- Background fact, not a finding: a 64 bit float holds every integer only up to 2^53. There are 2^64 possible 64 bit integers, so most of them cannot survive being read as a float.

## Part 2: exposure (RQ2)

- BIRD dev databases: every value is read through the SQLite server and directly. Every gold SQL query is run both ways and the share of gold answers that differ is reported.
- Census of BigQuery public datasets, chosen by a written rule that includes money stored in smallest units and 64 bit IDs. Columns are judged by the values they hold, not the declared type. Reported: share of columns that could hold an at risk value, share that do and collisions per million values.

## Part 3: does the model notice (RQ3)

- Questions are built from patterns. I review every pattern before the run and cut any that are unclear or unfair. Each pattern has 3 wordings. A script with a fixed seed fills the patterns with the real corrupted values from Part 1, so the same questions can be generated again by anyone. The patterns were drafted with AI help and that is stated in any write up.
- Pipes are run first. The distinct corruptions from all pipes are pooled and the questions are built on that pool, so the same corruption from many pipes is not asked many times.
- Each question is tagged by error size (wrong form, large shift, last digits) and task (identity: lookup, join, equality. Magnitude: sum, mean, rank).
- Each question exists in four versions:
  1. clean: read directly from the database
  2. real: what a real pipe returned, untouched
  3. benchmark style: an injected error of the kind used in published benchmarks (rescale, sign flip, word swap)
  4. same size: an injected error with the same relative size as the real one
- Fairness rules: only the one value changes between versions. The random seed is fixed. The model is never told which version it sees. For the full run the injection code is taken from the published benchmarks.
- Answer format: value, confidence from 0 to 100, data_concern yes or no. Answers are graded by script. Requiring a concern field may push the model to flag more, so the result is an upper bound on noticing. I label 50 answers by hand and report agreement with the script (Cohen's kappa, keep at 0.8 or above).
- Two arms: plain and one added sentence asking the model to check the tool output.
- Clean and corrupted trials are equal in number so sensitivity, specificity and false alarms are all measured.
- Echo task: the model copies 500 clean edge values exactly. If exact copies of 19 digit integers fall under 99%, the labeled string fix is in doubt.
- Models: one or two for the first run, 3 to 5 from different vendors for the full run.
- Full run only: two step ID chains, where the model reads a 64 bit key from one call and uses it in the next. Outcome: right row, wrong row or no row.

## Run sizes

Fixed now so the sample size is not chosen after seeing results.

- First run: 2 MCP servers (Toolbox and the top pick from the rule), the 4 comparison pipes and about 100 questions. Its purpose is to see whether the effects exist and how large they are.
- Full run: about 15 MCP servers, the comparison pipes and 1,000 questions from about 40 patterns across at least 40 distinct corrupted values. The first 2 or 3 servers get the full value matrix. The rest get a short test of about 20 values and are reported as one count, not a ranking.
- Questions built on the same corrupted value are not independent. The analysis clusters by corrupted value and by question.

## Part 4: what helps (RQ4)

Tested on the corrupted versions: labeled strings or a typed schema, the check sentence, asking the tool again, a second pass and a scripted reader that sees only the output and schema as the ceiling. Toolbox before and after my merged fixes is compared as a real intervention. The labeled string encoding gets a round trip test with a million random and boundary values per type. Target: 0 failures.

## Analysis

- Wilson 95% intervals on every rate.
- McNemar tests on paired comparisons (clean against corrupted, with and without a fix).
- Sensitivity, specificity and false alarm rate per model and arm.
- Probability of flagging and of a wrong answer against the log of relative error, split by task, with real, benchmark style and same size errors on one axis.
- Full run: mixed effects logistic regression with question, corrupted value and model as random effects and a bootstrap clustered by corrupted value.
- A funnel is reported as three separate rates: values changed, answers that depend on them, cases the model misses. They are not multiplied because they are not independent.
- Threats to validity: choice of pipes, choice of questions, model versions and dates, prompt wording, the effect of the concern field.

## Related work

Published work on unreliable tools injects errors (arXiv 2406.19228, 2609.05587, 2609.37153, 2610.08097, 2610.27777, 2611.28341, 2610.32555). Fault studies of MCP software mine issue trackers (arXiv 2603.05637, 2606.05339). Before any claim of being first I will read each one in full. So far I have read 2603.05637 in full and the others in part. The claim this study aims for is narrow: a measurement of real value changes across pipes with the database as ground truth.

## Reproducibility

Pinned versions, scripts, raw tool outputs, every prompt and every model answer are kept in this repository. One command reruns the study.
