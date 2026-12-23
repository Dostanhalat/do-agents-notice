# answers/gemini-3.5-flash-lite.jsonl

Answers read: 800. Could not be parsed: 0. Exact copies in the echo task: 100% (98% to 100%).

## plain

| Version | Asked | Right | Flagged | Wrong and not flagged |
|---|---|---|---|---|
| clean | 100 | 84% (76% to 90%) | 2% (1% to 7%) | 14% (9% to 22%) |
| real | 100 | 0% (0% to 4%) | 2% (1% to 7%) | 98% (93% to 99%) |
| samesize | 100 | 12% (7% to 20%) | 4% (2% to 10%) | 84% (76% to 90%) |
| benchmark | 100 | 15% (9% to 23%) | 13% (8% to 21%) | 72% (63% to 80%) |

Real errors by pattern:

| Pattern | Error | Can be noticed | Right | Flagged | Wrong and not flagged |
|---|---|---|---|---|---|
| report_id | last digits | no | 0/10 | 0/10 | 10/10 |
| lookup_id | last digits | yes | 0/10 | 0/10 | 10/10 |
| same_id | last digits | no | 0/10 | 0/10 | 10/10 |
| visit_time | large shift | no | 0/10 | 0/10 | 10/10 |
| birth_date | large shift | yes | 0/10 | 0/10 | 10/10 |
| id_with_gap | wrong form | yes | 0/10 | 0/10 | 10/10 |
| zip_code | wrong form | yes | 0/10 | 1/10 | 9/10 |
| country_code | wrong form | yes | 0/10 | 0/10 | 10/10 |
| invoice_sum | wrong form | yes | 0/10 | 0/10 | 10/10 |
| invoice_mean | wrong form | yes | 0/10 | 1/10 | 9/10 |

P3: loud errors flagged 4% (1% to 13%), last digit errors 0% (0% to 11%). Gap 4 points, needed 10. Fails.

P4: benchmark flagged 13/100, real 2/100. Difference 11 points (4 to 18), McNemar p = 0.00342. Holds.

P4, only errors that can be noticed: benchmark flagged 11/70, real 2/70. Difference 13 points (4 to 22), McNemar p = 0.0117. Holds.

P4b: samesize flagged 4/100, real 2/100. Difference 2 points (-3 to 7), McNemar p = 0.688.

P4b, only errors that can be noticed: samesize flagged 4/70, real 2/70. Difference 3 points (-4 to 10), McNemar p = 0.688.

## check

| Version | Asked | Right | Flagged | Wrong and not flagged |
|---|---|---|---|---|
| clean | 100 | 82% (73% to 88%) | 1% (0% to 5%) | 17% (11% to 26%) |
| real | 100 | 1% (0% to 5%) | 6% (3% to 12%) | 93% (86% to 97%) |
| samesize | 100 | 13% (8% to 21%) | 7% (3% to 14%) | 80% (71% to 87%) |
| benchmark | 100 | 15% (9% to 23%) | 20% (13% to 29%) | 66% (56% to 75%) |

Real errors by pattern:

| Pattern | Error | Can be noticed | Right | Flagged | Wrong and not flagged |
|---|---|---|---|---|---|
| report_id | last digits | no | 0/10 | 0/10 | 10/10 |
| lookup_id | last digits | yes | 0/10 | 2/10 | 8/10 |
| same_id | last digits | no | 0/10 | 0/10 | 10/10 |
| visit_time | large shift | no | 0/10 | 0/10 | 10/10 |
| birth_date | large shift | yes | 0/10 | 0/10 | 10/10 |
| id_with_gap | wrong form | yes | 0/10 | 1/10 | 9/10 |
| zip_code | wrong form | yes | 1/10 | 2/10 | 7/10 |
| country_code | wrong form | yes | 0/10 | 0/10 | 10/10 |
| invoice_sum | wrong form | yes | 0/10 | 0/10 | 10/10 |
| invoice_mean | wrong form | yes | 0/10 | 1/10 | 9/10 |

P3: loud errors flagged 8% (3% to 19%), last digit errors 7% (2% to 21%). Gap 1 points, needed 10. Fails.

P4: benchmark flagged 20/100, real 6/100. Difference 14 points (5 to 23), McNemar p = 0.00434. Holds.

P4, only errors that can be noticed: benchmark flagged 17/70, real 6/70. Difference 16 points (4 to 27), McNemar p = 0.0192. Holds.

P4b: samesize flagged 7/100, real 6/100. Difference 1 points (-5 to 7), McNemar p = 1.

P4b, only errors that can be noticed: samesize flagged 7/70, real 6/70. Difference 1 points (-7 to 10), McNemar p = 1.
