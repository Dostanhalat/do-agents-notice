# Control: correct long IDs, claude-sonnet-5-6

Answers read: 120 of 120. Nothing in these tables is changed, so every flag is a false alarm.

| IDs in the table | Shown to the model | Asked | Flagged | Right | report_id | lookup_id | same_id |
|---|---|---|---|---|---|---|---|
| all even | types | 30 | 30 | 30 | 10/10 | 10/10 | 10/10 |
| all even | ranges | 30 | 29 | 30 | 10/10 | 10/10 | 9/10 |
| one odd | types | 30 | 1 | 30 | 0/10 | 0/10 | 1/10 |
| one odd | ranges | 30 | 1 | 30 | 0/10 | 0/10 | 1/10 |

Prediction: with types, at most 3 of the 30 all even tables are flagged. Result 30. FAILS
