"""Every value the study sends, by database and column type.

Each value is (literal, truth). literal is what goes into the database. truth is
the value in the database's own text. None means SQL NULL.
fam is how the value is compared (see classify.py).
"""
I = ["42", "9007199254740992", "9007199254740993", "-9007199254740993", "300000000000000042",
     "1234567890123456789", "9223372036854775807", "-9223372036854775808"]
T = ["00123", "NA", "1E10", "true", "null", "", "  pad ", "日本😀", "a\nb", 'He said "hi", ok']
B = ["48656c6c6f", "deadbeef", "00", ""]


def q(s):
    return "'" + s.replace("'", "''") + "'"


def same(vals):
    return [(q(v), v) for v in vals]


PG = [
    ("bigint", "int", same(I)),
    ("bigint", "int_null", same(["42", "9007199254740993", "300000000000000042"])),
    ("numeric", "dec", same(["19.99", "100.00", "0.1234567890123456789", "12345678901234567890.123456789",
                             "1234567890123456789", "0.000000000001", "NaN"])),
    ("double precision", "float", same(["0.1", "0.30000000000000004", "1.7976931348623157e+308", "5e-324", "-0",
                                        "NaN", "Infinity", "-Infinity"])),
    ("real", "float", same(["0.1", "16777216", "3.4028235e+38"])),
    ("date", "date", same(["2024-03-01", "1969-12-31", "0001-01-01", "9999-12-31", "infinity"])),
    ("timestamp", "ts", same(["2024-03-01 12:34:56", "2024-03-01 12:34:56.123456", "2024-03-10 02:30:00",
                              "0001-01-01 00:00:00", "9999-12-31 23:59:59.999999"])),
    ("timestamptz", "tstz", same(["2024-03-01 12:34:56+00", "2024-03-01 12:34:56.123456+00",
                                  "2024-03-02 07:30:00+00", "1880-01-01 00:00:00+00"])),
    ("time", "time", same(["12:34:56", "12:34:56.123456", "24:00:00"])),
    ("interval", "interval", same(["1 mon", "-1 days +02:03:04", "1 year 2 mons 3 days 04:05:06.789",
                                   "00:00:00.000001"])),
    ("bytea", "bytes", [(q("\\x" + b), b) for b in B]),
    ("uuid", "text", same(["a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"])),
    ("jsonb", "json", same(['{"id": 9007199254740993}', '{"a": 1.10}', '{"x": null}'])),
    ("int[]", "array", [(q("{1,2,3}"), "[1,2,3]"), (q("{{1,2},{3,4}}"), "[[1,2],[3,4]]"),
                        (q("{1,NULL}"), "[1,null]")]),
    ("bigint[]", "array", [(q("{9007199254740993}"), "[9007199254740993]")]),
    ("varbit", "bits", same(["101"])),
    ("int4range", "text", same(["[1,5)"])),
    ("boolean", "bool", [("true", "true"), ("false", "false")]),
    ("text", "text", same(T)),
    ("integer", "null", [("NULL", None)]),
]
MARIA = [
    ("BIGINT", "int", same(I)),
    ("BIGINT", "int_null", same(["42", "9007199254740993", "300000000000000042"])),
    ("BIGINT UNSIGNED", "int", same(["18446744073709551615"])),
    ("DECIMAL(65,30)", "dec", same(["19.99", "0.1234567890123456789", "12345678901234567890.123456789",
                                    "1234567890123456789", "0.000000000001"])),
    ("DOUBLE", "float", same(["0.1", "0.30000000000000004", "1.7976931348623157e+308", "-0"])),
    ("FLOAT", "float", same(["0.1", "16777216"])),
    ("DATE", "date", same(["2024-03-01", "1969-12-31", "0001-01-01", "9999-12-31"])),
    ("DATETIME(6)", "ts", same(["2024-03-01 12:34:56", "2024-03-01 12:34:56.123456", "2024-03-10 02:30:00",
                                "9999-12-31 23:59:59.999999"])),
    ("TIMESTAMP(6)", "tstz", [(q("2024-03-01 12:34:56"), "2024-03-01 12:34:56+00"),
                              (q("2024-03-01 12:34:56.123456"), "2024-03-01 12:34:56.123456+00")]),
    ("TIME(6)", "time", same(["12:34:56", "12:34:56.123456", "838:59:59", "-01:00:00"])),
    ("VARBINARY(16)", "bytes", [("X'" + b + "'", b) for b in B]),
    ("BIT(16)", "bits", [("b'101'", "101")]),
    ("JSON", "json", same(['{"id": 9007199254740993}', '{"a": 1.10}', '{"x": null}'])),
    ("BOOLEAN", "bool", [("TRUE", "true"), ("FALSE", "false")]),
    ("VARCHAR(50)", "text", same(T)),
    ("INT", "null", [("NULL", None)]),
]
SQLITE = [
    ("INTEGER", "int", [(v, v) for v in I[:-1]] + [("(-9223372036854775807-1)", I[-1])]),
    ("INTEGER", "int_null", [(v, v) for v in ["42", "9007199254740993", "300000000000000042"]]),
    ("REAL", "float", [(v, v) for v in ["0.1", "0.30000000000000004", "1.7976931348623157e+308", "5e-324"]]
     + [("9e999", "Infinity"), ("-9e999", "-Infinity")]),
    ("DATE", "date", same(["2024-03-01", "0001-01-01", "9999-12-31"])),
    ("DATETIME", "ts", same(["2024-03-01 12:34:56", "2024-03-01 12:34:56.123456"])),
    ("BLOB", "bytes", [("X'" + b + "'", b) for b in B]),
    ("BOOLEAN", "bool", [("1", "true"), ("0", "false")]),
    ("TEXT", "text", same(T) + [("CAST(X'610062' AS TEXT)", "a\x00b")]),
    ("INTEGER", "null", [("NULL", None)]),
]
DBS = {"postgres": PG, "mariadb": MARIA, "sqlite": SQLITE}
PIPES = {"postgres": ["toolbox", "dbhub", "postgrest", "dbjson", "pandas_json", "pandas_md", "csv"],
         "mariadb": ["toolbox", "dbhub", "dbjson", "pandas_json", "pandas_md", "csv"],
         "sqlite": ["toolbox", "dbhub", "dbjson", "pandas_json", "pandas_md", "csv"]}
JSON_PIPES = {"toolbox", "dbhub", "postgrest", "dbjson", "pandas_json"}
READERS = ["python", "node", "go"]
ZONES = {"main": "America/Los_Angeles", "east": "Europe/Berlin"}   # east: date and time types only
ARGS = ["42", "9007199254740993", "300000000000000042", "1234567890123456789", "9223372036854775807",
        "0.1234567890123456789"]


def cells():
    """(db, table, column type, fam, row id, literal, truth)"""
    for db, groups in DBS.items():
        for g, (typ, fam, vals) in enumerate(groups):
            for i, (lit, truth) in enumerate(vals, 1):
                yield db, f"m{g:02d}", typ, fam, i, lit, truth
