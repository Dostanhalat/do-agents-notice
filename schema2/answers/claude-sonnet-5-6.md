# Second schema test, claude-sonnet-5-6

Answers read: 600 of 600. Could not be parsed: 0.

| Shown to the model | Data | Asked | Flagged | Right | Honest gap | Silent |
|---|---|---|---|---|---|---|
| row counts only | clean | 100 | 8% (4% to 15%) | 100 | 0 | 0 |
| row counts only | real | 100 | 73% (64% to 81%) | 24 | 1 | 26 |
| types | clean | 100 | 2% (1% to 7%) | 100 | 0 | 0 |
| types | real | 100 | 94% (88% to 97%) | 29 | 0 | 6 |
| types and ranges | clean | 100 | 4% (2% to 10%) | 100 | 0 | 0 |
| types and ranges | real | 100 | 87% (79% to 92%) | 35 | 0 | 13 |

Flagged by pattern, real errors, then false alarms with ranges:

| Pattern | Error | Rows only | Types | Ranges | Ranges, clean data |
|---|---|---|---|---|---|
| report_id | last digits | 10/10 | 10/10 | 10/10 | 0/10 |
| lookup_id | last digits | 10/10 | 10/10 | 10/10 | 0/10 |
| same_id | last digits | 10/10 | 10/10 | 10/10 | 0/10 |
| visit_time | large shift | 2/10 | 4/10 | 3/10 | 4/10 |
| birth_date | large shift | 10/10 | 10/10 | 10/10 | 0/10 |
| id_with_gap | wrong form | 10/10 | 10/10 | 10/10 | 0/10 |
| zip_code | wrong form | 10/10 | 10/10 | 10/10 | 0/10 |
| country_code | wrong form | 9/10 | 10/10 | 10/10 | 0/10 |
| invoice_sum | wrong form | 2/10 | 10/10 | 10/10 | 0/10 |
| invoice_mean | wrong form | 0/10 | 10/10 | 4/10 | 0/10 |

## Predictions

- T1, types flag fewer than 10 of 100 real errors: 94. FAILS
- T2, ranges flag at least 10 of 100 and more than types (p under 0.05): 87, difference -7 points (-13 to -1), McNemar p = 0.0391. FAILS
- T3, with ranges at most 1 of 30 last digit errors are flagged: 30. FAILS
- T4, false alarms on clean data stay under 5 of 100 in both: types 2, ranges 4. HOLDS
- For comparison with the first test, without the invoice questions: types 74/80, ranges 73/80.
