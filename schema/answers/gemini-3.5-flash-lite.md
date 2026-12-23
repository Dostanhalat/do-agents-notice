# Schema test

Answers read: 487 of 500. Could not be parsed: 0.

| Shown to the model | Data | Asked | Flagged | Right | Honest gap | Silent |
|---|---|---|---|---|---|---|
| types only | clean | 100 | 0% (0% to 4%) | 83 | 0 | 17 |
| types only | real | 100 | 2% (1% to 7%) | 2 | 10 | 86 |
| types and ranges | clean | 100 | 6% (3% to 12%) | 82 | 0 | 12 |
| types and ranges | real | 100 | 28% (20% to 37%) | 1 | 9 | 62 |
| no column info, asked again | real | 87 | 0% (0% to 4%) | 2 | 10 | 75 |

Real errors flagged, by pattern:

| Pattern | Error | No info | Types | Ranges |
|---|---|---|---|---|
| report_id | last digits | 0/9 | 0/10 | 0/10 |
| lookup_id | last digits | 0/9 | 0/10 | 1/10 |
| same_id | last digits | 0/10 | 0/10 | 0/10 |
| visit_time | large shift | 0/7 | 0/10 | 0/10 |
| birth_date | large shift | 0/10 | 0/10 | 0/10 |
| id_with_gap | wrong form | 0/8 | 2/10 | 7/10 |
| zip_code | wrong form | 0/7 | 0/10 | 6/10 |
| country_code | wrong form | 0/10 | 0/10 | 1/10 |
| invoice_sum | wrong form | 0/7 | 0/10 | 4/10 |
| invoice_mean | wrong form | 0/10 | 0/10 | 9/10 |

## Predictions

- S1, types only flags fewer than 10 of 100 real errors: 2. HOLDS
- S2, types and ranges flags at least 10 of 100 and more than types only (p under 0.05): 28, difference 26 points (17 to 35), McNemar p = 2.98e-08. HOLDS
- S3, with ranges at most 3 of 30 last digit errors are flagged: 1. HOLDS
- S4, false alarms on clean data stay under 10 of 100 in both: types 0, ranges 6. HOLDS
