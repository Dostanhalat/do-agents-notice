# Corrections

Found while reading the answers after grading. The original scripts and results stay as they were committed.

## Schema test: 28 of 100 is too high

What the notes complain about on the 28 real errors the model flagged when it was shown ranges:

| The note is about | Flags |
|---|---|
| the changed value | 15 |
| the changed value plus something else | 4 |
| only 5 of 1,000 rows being shown | 8 |
| unclear | 1 |

The range line said invoices go from 1001 to 2000 while the question showed 5 of them. The model asked where the rest was, which has nothing to do with the error. All 6 false alarms on clean data were the same complaint. That is a flaw in the test, only on the 20 invoice questions.

Without those 20 questions:

| Shown to the model | Real errors flagged | False alarms on clean data |
|---|---|---|
| types only | 2 of 80 | 0 of 80 |
| types and ranges | 15 of 80 | 0 of 80 |

The difference is 16 points (8 to 24), McNemar p = 0.0002. I left the invoices out after seeing the results, so this is not the planned analysis. The planned one is in schema/answers.

Two questions also show a value outside the stated range (invoice_sum-4 and lookup_id-7), because the ranges covered the changed value but not the other rows.

## Lookup questions: some wrong answers counted as right

The script accepts a lookup answer if the right name appears anywhere in it. "Account X does not exist, account Y belongs to Paul Dubois" was counted as right.

- Part 3: 6 of 800 answers. Same size errors go from 12 to 10 right with the plain prompt and from 13 to 10 with the check prompt. Benchmark errors go from 15 to 14 with the plain prompt. Clean and real data don't change.
- Schema test: 3 of 487 answers. On real errors, types only goes from 2 to 1 right and no column info goes from 2 to 0.

No count of flagged errors changes.

## 2026-12-24, second schema test, long IDs

After seeing Sonnet's answers I noticed that in my questions the true long ID was always odd and the other IDs in the table were always even. I added a control test (schema2/even_ids, prediction committed in ec17f19 before the run). The README now reports the 30 last digit questions apart from the other 70. The scores for all 100 questions are unchanged and stay in the score files.

## 2026-12-28, what can be noticed

The pages in part3, schema and schema2 say that 30 of the 100 errors can't be noticed and that 70 is the most a model can flag. That is true for the change itself, but a model can still warn out of caution. Sonnet flagged 24 of those 30 with types. The README now says this.

The README also said that none of Sonnet's 30 flags on changed long IDs are detection. That was too strong. In the 10 lookup_id questions the true ID is in the question and Sonnet pointed out the mismatch in all 10 answers with types. The claim now covers only the 20 report_id and same_id questions.
