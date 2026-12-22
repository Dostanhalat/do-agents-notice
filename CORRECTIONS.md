# Corrections after the first run

The first run of Part 1 was on 2026-12-21, after the predictions were committed. I then read every value labeled changed and found six comparison rules that were too strict. These corrections were made after seeing the data. All of them turn a "changed" into "form" or "exact". None goes the other way. The raw replies are untouched and part1/results/RESULTS-as-run.md keeps the original scores.

1. MariaDB FLOAT 16777216. MariaDB itself shows this value as 16777200. The pipes repeated what the database says, so this was a mistake in my test value.
2. pandas prints a time or an interval as a number of microseconds. The value can be recovered.
3. Ranges sent as an object with bounds or with a space added. The value can be recovered.
4. Toolbox sends the largest unsigned BIGINT as base64 of its digits. The value can be recovered.
5. Infinity written as inf or as 9.0e+999. The value can be recovered.
6. SQLite text that arrives without quotes but with the same characters.

26 labels changed. P1 and P7 have the same outcome before and after.

## Limits

- The matrix is made of edge values on purpose. The share of values that change here says nothing about how often real data changes. That is Part 2.
- P1 holds with exactly the 3 kinds it needed.
- In P7 every change came from a parameter declared as float. Integer and string parameters arrived exact. DBHub refuses integers above 2^53 with an error, which is safe but means they cannot be sent that way.
- MariaDB stands in for MySQL.
