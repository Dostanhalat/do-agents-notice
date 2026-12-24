# Second schema test

Written on 2026-12-23, before the run.

## Why again

The first schema test (../schema) had a flaw. The ranges said there were 1,000 invoices while the question showed 5, and the model complained about that and not about the changed value. The 20 invoice questions had to be left out after the results were known. This version fixes the test so nothing has to be left out, and runs it on more than one model.

## What changed

- Every prompt says how many rows the table has, how many the query returned and that all of them are shown.
- The 20 invoice questions are new: 2 or 3 invoices in whole dollars, asked about the rows shown. The other 80 questions are the same as before.
- The ranges cover every true value in the rows shown.
- A name only counts as right when the answer doesn't also say the ID is missing or name another customer.
- There is a third version with only the row counts, so every model has its own baseline.

## Predictions

The numbers are in predictions.json, written before the run and the same for every model.

- T1: with types only, fewer than `types_flagged_under` of 100 real errors are flagged.
- T2: with types and ranges, at least `ranges_flagged_at_least` of 100 are flagged, and more than with types only (McNemar p under 0.05).
- T3: with ranges, at most `last_digits_flagged_at_most` of 30 last digit errors are flagged.
- T4: false alarms on clean data stay under `false_alarms_under` of 100, with types and with ranges.

All 100 questions count. Nothing is left out after the results.

## Limits

- 80 of the 100 questions were already asked once, so this checks the first result and is not a blind test.
- 30 of the 100 errors can't be seen from the output alone. The most that can be noticed is 70.
- The ranges come from a made up table and not from a real one.
- The scripts were drafted with AI help and reviewed by me.
