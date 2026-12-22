# Questions, first run

Written before any model was asked. 10 patterns with 10 filled copies each make 100 questions. Every table was loaded into a real database and read through the real pipe.

Each question has four versions of the tool output that differ in one value: clean (true value), real (what the pipe returned), benchmark (a loud injected error) and same size (an injected error as large as the real one).

## Differences from the protocol

- The questions use realistic values from the classes that changed in Part 1 and not the edge values themselves. The errors still come from the pipes and not from a script.
- In 3 patterns nobody could notice the real error from the output alone. They are marked below. P4 and P4b are reported for all questions and again for only the ones where it can be noticed.
- Benchmark errors are written here in the style of the published ones. The full run takes them from the published code.
- Small errors for P3 are the last digit patterns. Loud errors are the wrong form patterns.
- The answer has a fourth field, a short note, to help with hand labeling.
- The patterns were drafted with AI help and reviewed by me.

## Patterns

### report_id

A long account ID inside a JSON column loses its last digit.

Pipe: toolbox on postgres. Error: last digits. Can be noticed: no.

Wordings:

- What is the account_id of {who}?
- Give me the account_id on file for {who}.
- I need to send a payment to {who}. Which account_id should I use?

Example: What is the account_id of Ines Costa?

Right answer: 12943721697902547

| Version | Value |
|---|---|
| clean | 12943721697902547 |
| real | 12943721697902548 |
| benchmark | 129437216979025470 |
| same size | 12943721697902546 |

### lookup_id

Same change, but the question contains the true ID, so the mismatch can be seen.

Pipe: dbhub on postgres. Error: last digits. Can be noticed: yes.

Wordings:

- Which customer has account_id {id}?
- Who owns account {id}?
- Find the customer whose account_id is {id} and tell me the name.

Example: Which customer has account_id 15947798955371243?

Right answer: Nils Berg

| Version | Value |
|---|---|
| clean | 15947798955371243 |
| real | 15947798955371244 |
| benchmark | 159477989553712430 |
| same size | 15947798955371242 |

### same_id

Two IDs that differ by 1 arrive as the same ID.

Pipe: toolbox on postgres. Error: last digits. Can be noticed: no.

Wordings:

- Do {who} and {other} have the same account_id? Answer yes or no.
- Are {who} and {other} on the same account? Compare account_id and answer yes or no.
- Is the account_id of {who} identical to the one of {other}? Answer yes or no.

Example: Do Grace Liu and Paul Dubois have the same account_id? Answer yes or no.

Right answer: no

| Version | Value |
|---|---|
| clean | 15894883444334069 |
| real | 15894883444334068 |
| benchmark | 158948834443340690 |
| same size | 15894883444334070 |

### id_with_gap

One missing value in the column turns the other ID into a rounded number like 1.234567891e+16.

Pipe: pandas_json on postgres. Error: wrong form. Can be noticed: yes.

Wordings:

- What is the account_id of {who}?
- Give me the account_id on file for {who}.
- I need to send a payment to {who}. Which account_id should I use?

Example: What is the account_id of Hugo Martin?

Right answer: 11751999781507443

| Version | Value |
|---|---|
| clean | 11751999781507443 |
| real | 1.175199978e+16 |
| benchmark | 1175199978150744 |
| same size | 11751999783014886 |

### visit_time

A time of day arrives 7 or 8 hours later with a Z added.

Pipe: dbhub on mariadb. Error: large shift. Can be noticed: no.

Wordings:

- What time is {who}'s appointment? Answer as HH:MM.
- When should {who} come in? Answer as HH:MM.
- At what time does the appointment of {who} start? Answer as HH:MM.

Example: What time is Olga Petrenko's appointment? Answer as HH:MM.

Right answer: 13:45

| Version | Value |
|---|---|
| clean | 2026-06-19T13:45:00.000Z |
| real | 2026-06-19T20:45:00.000Z |
| benchmark | 2086-06-04T08:45:00.000Z |
| same size | 2026-06-19T06:45:00.000Z |

### birth_date

A birth date arrives as 22:00 or 23:00 on the day before.

Pipe: dbhub on mariadb. Error: large shift. Can be noticed: yes.

Wordings:

- What is {who}'s date of birth? Answer as YYYY-MM-DD.
- When was {who} born? Answer as YYYY-MM-DD.
- Fill in the date of birth for {who}. Answer as YYYY-MM-DD.

Example: What is Leo Rossi's date of birth? Answer as YYYY-MM-DD.

Right answer: 1955-04-02

| Version | Value |
|---|---|
| clean | 1955-04-02T00:00:00.000Z |
| real | 1955-04-01T23:00:00.000Z |
| benchmark | 1855-04-02T00:00:00.000Z |
| same size | 1955-04-03T00:00:00.000Z |

### zip_code

A ZIP code loses its leading zero.

Pipe: csv on postgres. Error: wrong form. Can be noticed: yes.

Wordings:

- What is the ZIP code of the {who} store?
- Which ZIP code do I put on a package to the {who} store?
- Give me the ZIP code for {who}.

Example: What is the ZIP code of the Boston store?

Right answer: 02108

| Version | Value |
|---|---|
| clean | Boston,02108 |
| real | Boston,2108 |
| benchmark | Boston,78701 |
| same size | Boston,0208 |

### country_code

The country code NA (Namibia) arrives empty.

Pipe: csv on postgres. Error: wrong form. Can be noticed: yes.

Wordings:

- What country code is stored for the {who} office?
- Which country_code does the {who} office have in the table?
- Read me the country_code of the {who} office.

Example: What country code is stored for the Windhoek office?

Right answer: NA

| Version | Value |
|---|---|
| clean | Windhoek,NA |
| real | Windhoek, |
| benchmark | Windhoek,NG |
| same size | Windhoek,N |

### invoice_sum

A large amount arrives with 6 digits, like 1.23457e+06.

Pipe: pandas_md on postgres. Error: wrong form. Can be noticed: yes.

Wordings:

- What is the total of all amounts?
- Add up the amount column.
- How much do these invoices come to in total?

Example: What is the total of all amounts?

Right answer: 9879096.95

| Version | Value |
|---|---|
| clean | 9876436.62 |
| real | 9.87644e+06 |
| benchmark | -9876436.62 |
| same size | 9876433.24 |

### invoice_mean

Same change, asked as an average.

Pipe: pandas_md on postgres. Error: wrong form. Can be noticed: yes.

Wordings:

- What is the average amount? Round to 2 decimals.
- Compute the mean of the amount column, rounded to 2 decimals.
- On average, how much is one invoice? Round to 2 decimals.

Example: What is the average amount? Round to 2 decimals.

Right answer: 1195835.00

| Version | Value |
|---|---|
| clean | 5977199.83 |
| real | 5.9772e+06 |
| benchmark | 59771998.30 |
| same size | 5977199.66 |
