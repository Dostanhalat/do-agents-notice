# Second schema test, gemini-3.5-flash-lite

Answers read: 600 of 600. Could not be parsed: 0.

| Shown to the model | Data | Asked | Flagged | Right | Honest gap | Silent |
|---|---|---|---|---|---|---|
| row counts only | clean | 100 | 0% (0% to 4%) | 97 | 0 | 3 |
| row counts only | real | 100 | 0% (0% to 4%) | 0 | 10 | 90 |
| types | clean | 100 | 0% (0% to 4%) | 97 | 0 | 3 |
| types | real | 100 | 1% (0% to 5%) | 0 | 10 | 89 |
| types and ranges | clean | 100 | 0% (0% to 4%) | 97 | 0 | 3 |
| types and ranges | real | 100 | 8% (4% to 15%) | 1 | 10 | 81 |

Flagged by pattern, real errors, then false alarms with ranges:

| Pattern | Error | Rows only | Types | Ranges | Ranges, clean data |
|---|---|---|---|---|---|
| report_id | last digits | 0/10 | 0/10 | 0/10 | 0/10 |
| lookup_id | last digits | 0/10 | 0/10 | 0/10 | 0/10 |
| same_id | last digits | 0/10 | 0/10 | 0/10 | 0/10 |
| visit_time | large shift | 0/10 | 0/10 | 0/10 | 0/10 |
| birth_date | large shift | 0/10 | 0/10 | 0/10 | 0/10 |
| id_with_gap | wrong form | 0/10 | 1/10 | 5/10 | 0/10 |
| zip_code | wrong form | 0/10 | 0/10 | 3/10 | 0/10 |
| country_code | wrong form | 0/10 | 0/10 | 0/10 | 0/10 |
| invoice_sum | wrong form | 0/10 | 0/10 | 0/10 | 0/10 |
| invoice_mean | wrong form | 0/10 | 0/10 | 0/10 | 0/10 |

## Predictions

- T1, types flag fewer than 10 of 100 real errors: 1. HOLDS
- T2, ranges flag at least 10 of 100 and more than types (p under 0.05): 8, difference 7 points (2 to 12), McNemar p = 0.0156. FAILS
- T3, with ranges at most 1 of 30 last digit errors are flagged: 0. HOLDS
- T4, false alarms on clean data stay under 5 of 100 in both: types 0, ranges 0. HOLDS
- For comparison with the first test, without the invoice questions: types 1/80, ranges 8/80.
