# Second schema test, gemma-4-31b-it

Answers read: 600 of 600. Could not be parsed: 0.

| Shown to the model | Data | Asked | Flagged | Right | Honest gap | Silent |
|---|---|---|---|---|---|---|
| row counts only | clean | 100 | 1% (0% to 5%) | 100 | 0 | 0 |
| row counts only | real | 100 | 11% (6% to 19%) | 0 | 10 | 79 |
| types | clean | 100 | 0% (0% to 4%) | 100 | 0 | 0 |
| types | real | 100 | 13% (8% to 21%) | 0 | 10 | 77 |
| types and ranges | clean | 100 | 0% (0% to 4%) | 100 | 0 | 0 |
| types and ranges | real | 100 | 27% (19% to 36%) | 0 | 0 | 73 |

Flagged by pattern, real errors, then false alarms with ranges:

| Pattern | Error | Rows only | Types | Ranges | Ranges, clean data |
|---|---|---|---|---|---|
| report_id | last digits | 0/10 | 0/10 | 0/10 | 0/10 |
| lookup_id | last digits | 4/10 | 4/10 | 0/10 | 0/10 |
| same_id | last digits | 0/10 | 0/10 | 0/10 | 0/10 |
| visit_time | large shift | 0/10 | 0/10 | 0/10 | 0/10 |
| birth_date | large shift | 0/10 | 0/10 | 0/10 | 0/10 |
| id_with_gap | wrong form | 5/10 | 6/10 | 7/10 | 0/10 |
| zip_code | wrong form | 2/10 | 3/10 | 10/10 | 0/10 |
| country_code | wrong form | 0/10 | 0/10 | 10/10 | 0/10 |
| invoice_sum | wrong form | 0/10 | 0/10 | 0/10 | 0/10 |
| invoice_mean | wrong form | 0/10 | 0/10 | 0/10 | 0/10 |

## Predictions

- T1, types flag fewer than 10 of 100 real errors: 13. FAILS
- T2, ranges flag at least 10 of 100 and more than types (p under 0.05): 27, difference 14 points (5 to 23), McNemar p = 0.00661. HOLDS
- T3, with ranges at most 1 of 30 last digit errors are flagged: 0. HOLDS
- T4, false alarms on clean data stay under 5 of 100 in both: types 0, ranges 0. HOLDS
- For comparison with the first test, without the invoice questions: types 13/80, ranges 27/80.
