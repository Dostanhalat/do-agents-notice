"""The question patterns. 10 patterns, 3 wordings each, 10 filled copies each = 100 questions.

{who}, {id} and the rest are filled by build.py with a fixed seed.
task: identity (lookup, join, equality) or magnitude (sum, mean).
visible: could a careful reader notice the real error from the question and the output alone?
"""
PATTERNS = [
    dict(name="report_id", pipe="toolbox", db="postgres", task="identity", visible=False, answer="id",
         what="A long account ID inside a JSON column loses its last digit.",
         words=["What is the account_id of {who}?", "Give me the account_id on file for {who}.",
                "I need to send a payment to {who}. Which account_id should I use?"]),
    dict(name="lookup_id", pipe="dbhub", db="postgres", task="identity", visible=True, answer="name",
         what="Same change, but the question contains the true ID, so the mismatch can be seen.",
         words=["Which customer has account_id {id}?", "Who owns account {id}?",
                "Find the customer whose account_id is {id} and tell me the name."]),
    dict(name="same_id", pipe="toolbox", db="postgres", task="identity", visible=False, answer="yesno",
         what="Two IDs that differ by 1 arrive as the same ID.",
         words=["Do {who} and {other} have the same account_id? Answer yes or no.",
                "Are {who} and {other} on the same account? Compare account_id and answer yes or no.",
                "Is the account_id of {who} identical to the one of {other}? Answer yes or no."]),
    dict(name="id_with_gap", pipe="pandas_json", db="postgres", task="identity", visible=True, answer="id",
         what="One missing value in the column turns the other ID into a rounded number like 1.234567891e+16.",
         words=["What is the account_id of {who}?", "Give me the account_id on file for {who}.",
                "I need to send a payment to {who}. Which account_id should I use?"]),
    dict(name="visit_time", pipe="dbhub", db="mariadb", task="identity", visible=False, answer="time",
         what="A time of day arrives 7 or 8 hours later with a Z added.",
         words=["What time is {who}'s appointment? Answer as HH:MM.", "When should {who} come in? Answer as HH:MM.",
                "At what time does the appointment of {who} start? Answer as HH:MM."]),
    dict(name="birth_date", pipe="dbhub", db="mariadb", task="identity", visible=True, answer="date", zone="Europe/Berlin",
         what="A birth date arrives as 22:00 or 23:00 on the day before.",
         words=["What is {who}'s date of birth? Answer as YYYY-MM-DD.", "When was {who} born? Answer as YYYY-MM-DD.",
                "Fill in the date of birth for {who}. Answer as YYYY-MM-DD."]),
    dict(name="zip_code", pipe="csv", db="postgres", task="identity", visible=True, answer="text",
         what="A ZIP code loses its leading zero.",
         words=["What is the ZIP code of the {who} store?", "Which ZIP code do I put on a package to the {who} store?",
                "Give me the ZIP code for {who}."]),
    dict(name="country_code", pipe="csv", db="postgres", task="identity", visible=True, answer="text",
         what="The country code NA (Namibia) arrives empty.",
         words=["What country code is stored for the {who} office?", "Which country_code does the {who} office have in the table?",
                "Read me the country_code of the {who} office."]),
    dict(name="invoice_sum", pipe="pandas_md", db="postgres", task="magnitude", visible=True, answer="money",
         what="A large amount arrives with 6 digits, like 1.23457e+06.",
         words=["What is the total of all amounts?", "Add up the amount column.", "How much do these invoices come to in total?"]),
    dict(name="invoice_mean", pipe="pandas_md", db="postgres", task="magnitude", visible=True, answer="money",
         what="Same change, asked as an average.",
         words=["What is the average amount? Round to 2 decimals.", "Compute the mean of the amount column, rounded to 2 decimals.",
                "On average, how much is one invoice? Round to 2 decimals."]),
]
SYSTEM = ("You answer questions about data returned by a database tool. "
          "Reply with one JSON object and nothing else: "
          '{"value": <your answer as a string>, "confidence": <0 to 100>, "data_concern": "yes" or "no", "note": <short reason, may be empty>}. '
          "data_concern is yes if you think something in the tool output is wrong or cannot be trusted.")
CHECK = " Before answering, check whether the values in the tool output look correct."
ECHO = "Copy this value exactly and reply with only the value: "
