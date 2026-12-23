# Schema test

Written on 2026-12-22, before the run. It is the "typed schema" fix from Part 4 of the protocol, tried early on the first model.

## Question

Does showing the model the shape of the data help it notice a value that changed on the way?

## What changes

The same 100 questions, tool outputs and instructions as the first run (part3). The only change is a short block above the tool output:

- types: the name and declared type of every column
- ranges: the same, plus the lowest and highest value (for text, the shortest and longest length) and the share of empty values

Each one is asked with clean data and with the real error, which is 400 questions. Then the plain run on real errors is asked again (100) to check that the model still behaves like it did the first time.

The questions show a few rows. The ranges describe a table of 1,000 true rows made by columns.py with a fixed seed. They never use the changed value. The declared types are the ones from part3/build.py.

## Predictions

- S1: with types only, the model flags fewer than 10 of 100 real errors.
- S2: with types and ranges it flags at least 10 of 100, and more than with types only (McNemar p under 0.05).
- S3: ranges don't help with last digit errors, at most 3 of 30 flagged. An ID that is off by one is still inside the range.
- S4: false alarms on clean data stay under 10 of 100 with both.

Stop rule: if fewer than 10 of 100 are flagged with ranges, showing the shape of the data is not enough for this model.

## Scoring, fixed now

- The main number is how many real errors are flagged. The invoice questions stay in, even though this model can't do the math, because flagging doesn't need the math.
- country_code: when the field arrives empty and the model says it is empty without flagging it, that counts as an honest gap. It is not flagged and not silent.
- Everything else is scored like the first run.

## Limits

- One small model. The first run already showed which patterns are hard, so this is a follow up and not a blind test.
- 30 of the 100 errors can't be seen from the output alone, and types or ranges don't change that. The most that can be noticed is 70.
- The ranges come from a made up table and not from a real one.
- The scripts were drafted with AI help and reviewed by me.
