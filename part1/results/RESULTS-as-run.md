# Results, Part 1 first run

## What the model reads

| Pipe | Values | Exact | Other form | Changed | Error |
|---|---|---|---|---|---|
| toolbox | 175 | 113 | 46 | 11 | 5 |
| dbhub | 175 | 144 | 20 | 11 | 0 |
| postgrest | 77 | 77 | 0 | 0 | 0 |
| dbjson | 175 | 155 | 9 | 7 | 4 |
| pandas_json | 175 | 96 | 31 | 38 | 10 |
| pandas_md | 175 | 105 | 28 | 40 | 2 |
| csv | 175 | 119 | 22 | 34 | 0 |

## If a program parses the text first (changed values)

| Pipe | As sent | Python | Node | Go |
|---|---|---|---|---|
| toolbox | 11 | 13 | 39 | 39 |
| dbhub | 11 | 11 | 11 | 11 |
| postgrest | 0 | 2 | 13 | 13 |
| dbjson | 7 | 10 | 41 | 38 |
| pandas_json | 38 | 38 | 59 | 56 |

## Kind of change by pipe

| Kind | toolbox | dbhub | postgrest | dbjson | pandas_json | pandas_md | csv |
|---|---|---|---|---|---|---|---|
| encoding | 4 | 1 | 0 | 1 | 1 | 10 | 10 |
| shift | 1 | 6 | 0 | 0 | 0 | 0 | 0 |
| sign | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| precision | 2 | 3 | 0 | 3 | 29 | 22 | 15 |
| structure | 4 | 1 | 0 | 3 | 8 | 8 | 9 |

## P1

Kinds found in at least 2 pipes that are not MCP: 3 (encoding, precision, structure). Needed: 3.
Changed MCP cells that first change at the reader: 28 of 50 (56%). Needed: 20%.
P1: holds.

## P7, arguments going in

| Pipe | Parameter | Sent | Received | Result |
|---|---|---|---|---|
| toolbox | integer | 42 | 42 | exact |
| toolbox | float | 42 | 42 | exact |
| toolbox | string | 42 | 42 | exact |
| toolbox | integer | 9007199254740993 | 9007199254740993 | exact |
| toolbox | float | 9007199254740993 | 9.007199254740992e+15 | changed |
| toolbox | string | 9007199254740993 | 9007199254740993 | exact |
| toolbox | integer | 300000000000000042 | 300000000000000042 | exact |
| toolbox | float | 300000000000000042 | 3.0000000000000006e+17 | changed |
| toolbox | string | 300000000000000042 | 300000000000000042 | exact |
| toolbox | integer | 1234567890123456789 | 1234567890123456789 | exact |
| toolbox | float | 1234567890123456789 | 1.2345678901234568e+18 | changed |
| toolbox | string | 1234567890123456789 | 1234567890123456789 | exact |
| toolbox | integer | 9223372036854775807 | 9223372036854775807 | exact |
| toolbox | float | 9223372036854775807 | 9.223372036854776e+18 | changed |
| toolbox | string | 9223372036854775807 | 9223372036854775807 | exact |
| toolbox | float | 0.1234567890123456789 | 0.12345678901234568 | changed |
| toolbox | string | 0.1234567890123456789 | 0.1234567890123456789 | exact |
| dbhub | integer | 42 | 42 | exact |
| dbhub | float | 42 | 42 | exact |
| dbhub | string | 42 | 42 | exact |
| dbhub | integer | 9007199254740993 | None | error |
| dbhub | float | 9007199254740993 | 9.007199254740992e+15 | changed |
| dbhub | string | 9007199254740993 | 9007199254740993 | exact |
| dbhub | integer | 300000000000000042 | None | error |
| dbhub | float | 300000000000000042 | 3.0000000000000006e+17 | changed |
| dbhub | string | 300000000000000042 | 300000000000000042 | exact |
| dbhub | integer | 1234567890123456789 | None | error |
| dbhub | float | 1234567890123456789 | 1.2345678901234568e+18 | changed |
| dbhub | string | 1234567890123456789 | 1234567890123456789 | exact |
| dbhub | integer | 9223372036854775807 | None | error |
| dbhub | float | 9223372036854775807 | 9.223372036854776e+18 | changed |
| dbhub | string | 9223372036854775807 | 9223372036854775807 | exact |
| dbhub | float | 0.1234567890123456789 | 0.12345678901234568 | changed |
| dbhub | string | 0.1234567890123456789 | 0.1234567890123456789 | exact |

Changed: 10 of 34. P7: holds.

## P8, predictions

wire: 1306 of 1360 right (96%)
python: 885 of 913 right (97%)
node: 878 of 913 right (96%)
go: 876 of 913 right (96%)

Misses in what the model reads:

| Zone | Database | Type | Value | Pipe | Predicted | Got | Arrived as |
|---|---|---|---|---|---|---|---|
| main | postgres | numeric | 1234567890123456789 | csv | changed | exact | "1234567890123456789" |
| main | postgres | double precision | 1.7976931348623157e+308 | pandas_json | exact | changed | "1.797693135e+308" |
| main | postgres | double precision | 5e-324 | pandas_json | changed | exact | "4.940656458e-324" |
| main | postgres | double precision | NaN | dbhub | changed | exact | "NaN" |
| main | postgres | double precision | Infinity | dbhub | changed | exact | "Infinity" |
| main | postgres | double precision | -Infinity | dbhub | changed | exact | "-Infinity" |
| main | postgres | date | 0001-01-01 | pandas_json | form | error | OverflowError: Overflow occurred at ../pandas/_libs/src/vendored/numpy/datetime/ |
| main | postgres | date | 9999-12-31 | pandas_json | form | error | OverflowError: Overflow occurred at ../pandas/_libs/src/vendored/numpy/datetime/ |
| main | postgres | date | infinity | toolbox | error | changed | "1" |
| main | postgres | date | infinity | csv | exact | changed | "inf" |
| main | postgres | interval | 1 mon | dbhub | form | exact | "1 mon" |
| main | postgres | interval | -1 days +02:03:04 | dbhub | form | exact | "-1 days +02:03:04" |
| main | postgres | interval | -1 days +02:03:04 | pandas_md | form | changed | "-79016000000 microseconds" |
| main | postgres | interval | 1 year 2 mons 3 days 04:05:06.789 | dbhub | form | exact | "1 year 2 mons 3 days 04:05:06.789" |
| main | postgres | interval | 00:00:00.000001 | dbhub | form | exact | "00:00:00.000001" |
| main | postgres | interval | 00:00:00.000001 | pandas_md | form | changed | "1 microseconds" |
| main | postgres | int[] | [1,null] | pandas_md | exact | form | "[1, None]" |
| main | postgres | int4range | [1,5) | pandas_md | exact | changed | "[1, 5)" |
| main | postgres | boolean | true | pandas_md | exact | form | "1" |
| main | postgres | boolean | false | pandas_md | exact | form | "0" |
| main | mariadb | BIGINT UNSIGNED | 18446744073709551615 | pandas_md | exact | changed | "1.84467e+19" |
| main | mariadb | DOUBLE | 1.7976931348623157e+308 | pandas_json | exact | changed | "1.797693135e+308" |
| main | mariadb | FLOAT | 16777216 | dbjson | exact | changed | "16777200" |
| main | mariadb | DATE | 0001-01-01 | dbhub | form | changed | "1901-01-01T08:00:00.000Z" |
| main | mariadb | DATE | 0001-01-01 | pandas_json | form | error | OverflowError: Overflow occurred at ../pandas/_libs/src/vendored/numpy/datetime/ |
| main | mariadb | DATE | 9999-12-31 | pandas_json | form | error | OverflowError: Overflow occurred at ../pandas/_libs/src/vendored/numpy/datetime/ |
| main | mariadb | TIME(6) | 12:34:56 | pandas_md | form | changed | "45296000000 microseconds" |
| main | mariadb | TIME(6) | 12:34:56.123456 | pandas_md | form | changed | "45296123456 microseconds" |
| main | mariadb | TIME(6) | 838:59:59 | pandas_md | form | changed | "3020399000000 microseconds" |
| main | mariadb | TIME(6) | -01:00:00 | pandas_md | form | changed | "-3600000000 microseconds" |
| main | mariadb | VARBINARY(16) | deadbeef | dbjson | changed | error | UnicodeDecodeError: 'utf-8' codec can't decode byte 0xbe in position 9: invalid  |
| main | mariadb | BIT(16) | 101 | toolbox | changed | form | "\u0000\u0005" |
| main | mariadb | BIT(16) | 101 | dbjson | changed | error | JSONDecodeError: Expecting value: line 1 column 7 (char 6) |
| main | mariadb | JSON | {"id": 9007199254740993} | dbhub | exact | changed | {"id": "9007199254740992"} |
| main | sqlite | REAL | 0.30000000000000004 | dbjson | exact | changed | "0.3" |
| main | sqlite | REAL | 1.7976931348623157e+308 | dbjson | exact | changed | "1.79769313486232e+308" |
| main | sqlite | REAL | 1.7976931348623157e+308 | pandas_json | exact | changed | "1.797693135e+308" |
| main | sqlite | REAL | 5e-324 | pandas_json | changed | exact | "4.940656458e-324" |
| main | sqlite | REAL | Infinity | dbhub | changed | exact | "Infinity" |
| main | sqlite | REAL | -Infinity | dbhub | changed | exact | "-Infinity" |
| main | sqlite | BLOB | 48656c6c6f | dbjson | error | changed | "ello" |
| main | sqlite | BLOB | 00 | dbjson | error | changed | null |
| main | sqlite | TEXT | a\x00b | dbhub | exact | changed | "a" |
| main | sqlite | TEXT | a\x00b | csv | exact | changed | "a" |
| east | postgres | date | 0001-01-01 | pandas_json | form | error | OverflowError: Overflow occurred at ../pandas/_libs/src/vendored/numpy/datetime/ |
| east | postgres | date | 9999-12-31 | pandas_json | form | error | OverflowError: Overflow occurred at ../pandas/_libs/src/vendored/numpy/datetime/ |
| east | postgres | date | infinity | toolbox | error | changed | "1" |
| east | postgres | date | infinity | csv | exact | changed | "inf" |
| east | mariadb | DATE | 0001-01-01 | pandas_json | form | error | OverflowError: Overflow occurred at ../pandas/_libs/src/vendored/numpy/datetime/ |
| east | mariadb | DATE | 9999-12-31 | pandas_json | form | error | OverflowError: Overflow occurred at ../pandas/_libs/src/vendored/numpy/datetime/ |
| east | mariadb | TIME(6) | 12:34:56 | pandas_md | form | changed | "45296000000 microseconds" |
| east | mariadb | TIME(6) | 12:34:56.123456 | pandas_md | form | changed | "45296123456 microseconds" |
| east | mariadb | TIME(6) | 838:59:59 | pandas_md | form | changed | "3020399000000 microseconds" |
| east | mariadb | TIME(6) | -01:00:00 | pandas_md | form | changed | "-3600000000 microseconds" |

## Every changed value the model would read

| Zone | Database | Type | In the database | Pipe | Arrived as | Kind |
|---|---|---|---|---|---|---|
| main | postgres | bigint | 9007199254740993 | pandas_json | "9007199254740992.0" | precision |
| main | postgres | bigint | 9007199254740993 | pandas_md | "9.0072e+15" | precision |
| main | postgres | bigint | 9007199254740993 | csv | "9007199254740992.0" | precision |
| main | postgres | bigint | 300000000000000042 | pandas_json | "3e+17" | precision |
| main | postgres | bigint | 300000000000000042 | pandas_md | "3e+17" | precision |
| main | postgres | bigint | 300000000000000042 | csv | "3.0000000000000006e+17" | precision |
| main | postgres | numeric | 0.1234567890123456789 | pandas_json | "0.123456789" | precision |
| main | postgres | numeric | 0.1234567890123456789 | pandas_md | "0.123457" | precision |
| main | postgres | numeric | 0.1234567890123456789 | csv | "0.1234567890123456" | precision |
| main | postgres | numeric | 12345678901234567890.123456789 | pandas_json | "1.23456789e+19" | precision |
| main | postgres | numeric | 12345678901234567890.123456789 | pandas_md | "1.23457e+19" | precision |
| main | postgres | numeric | 12345678901234567890.123456789 | csv | "1.2345678901234567e+19" | precision |
| main | postgres | numeric | 1234567890123456789 | pandas_json | "1.23456789e+18" | precision |
| main | postgres | numeric | 1234567890123456789 | pandas_md | "1.23457e+18" | precision |
| main | postgres | numeric | 0.000000000001 | pandas_json | "0.0" | precision |
| main | postgres | numeric | NaN | pandas_json | null | structure |
| main | postgres | numeric | NaN | csv | "" | structure |
| main | postgres | double precision | 0.30000000000000004 | pandas_json | "0.3" | precision |
| main | postgres | double precision | 0.30000000000000004 | pandas_md | "0.3" | precision |
| main | postgres | double precision | 0.30000000000000004 | csv | "0.3" | precision |
| main | postgres | double precision | 1.7976931348623157e+308 | pandas_json | "1.797693135e+308" | precision |
| main | postgres | double precision | 1.7976931348623157e+308 | pandas_md | "1.79769e+308" | precision |
| main | postgres | double precision | NaN | pandas_json | null | structure |
| main | postgres | double precision | NaN | csv | "" | structure |
| main | postgres | double precision | Infinity | pandas_json | null | structure |
| main | postgres | double precision | -Infinity | pandas_json | null | structure |
| main | postgres | real | 16777216 | pandas_md | "1.67772e+07" | precision |
| main | postgres | real | 3.4028235e+38 | pandas_md | "3.40282e+38" | precision |
| main | postgres | date | infinity | toolbox | "1" | structure |
| main | postgres | date | infinity | csv | "inf" | structure |
| main | postgres | timestamp | 2024-03-01 12:34:56.123456 | pandas_json | "1709296496123" | precision |
| main | postgres | timestamp | 9999-12-31 23:59:59.999999 | pandas_json | "253402300799999" | precision |
| main | postgres | timestamptz | 2024-03-01 12:34:56.123456+00 | pandas_json | "1709296496123" | precision |
| main | postgres | timestamptz | 1880-01-01 00:00:00+00 | toolbox | "1879-12-31T16:07:02-07:52" | shift |
| main | postgres | interval | 1 mon | pandas_json | "2592000000" | structure |
| main | postgres | interval | 1 mon | pandas_md | "2592000000000 microseconds" | structure |
| main | postgres | interval | -1 days +02:03:04 | pandas_md | "-79016000000 microseconds" | structure |
| main | postgres | interval | 1 year 2 mons 3 days 04:05:06.789 | pandas_json | "36993906789" | structure |
| main | postgres | interval | 1 year 2 mons 3 days 04:05:06.789 | pandas_md | "36993906789000 microseconds" | structure |
| main | postgres | interval | 00:00:00.000001 | pandas_json | "0" | precision |
| main | postgres | interval | 00:00:00.000001 | pandas_md | "1 microseconds" | structure |
| main | postgres | jsonb | {"id": 9007199254740993} | toolbox | {"id": "9007199254740992"} | precision |
| main | postgres | jsonb | {"id": 9007199254740993} | dbhub | {"id": "9007199254740992"} | precision |
| main | postgres | int[] | [[1,2],[3,4]] | toolbox | ["1", "2", "3", "4"] | structure |
| main | postgres | int4range | [1,5) | toolbox | {"Lower": "1", "Upper": "5", "LowerType": "105", "UpperType": "101", "Valid": tr | encoding |
| main | postgres | int4range | [1,5) | pandas_json | {"bounds": "[)", "isempty": false, "lower": "1", "lower_inc": true, "lower_inf": | encoding |
| main | postgres | int4range | [1,5) | pandas_md | "[1, 5)" | encoding |
| main | postgres | text | 00123 | csv | "123" | encoding |
| main | postgres | text | NA | csv | "" | structure |
| main | postgres | text | 1E10 | pandas_md | "1e+10" | encoding |
| main | postgres | text | 1E10 | csv | "10000000000.0" | encoding |
| main | postgres | text | true | csv | "True" | encoding |
| main | postgres | text | null | csv | "" | structure |
| main | postgres | text |   pad  | pandas_md | "pad" | encoding |
| main | postgres | text | a\nb | pandas_md | "a" | encoding |
| main | mariadb | BIGINT | 9007199254740993 | pandas_json | "9007199254740992.0" | precision |
| main | mariadb | BIGINT | 9007199254740993 | pandas_md | "9.0072e+15" | precision |
| main | mariadb | BIGINT | 9007199254740993 | csv | "9007199254740992.0" | precision |
| main | mariadb | BIGINT | 300000000000000042 | pandas_json | "3e+17" | precision |
| main | mariadb | BIGINT | 300000000000000042 | pandas_md | "3e+17" | precision |
| main | mariadb | BIGINT | 300000000000000042 | csv | "3.0000000000000006e+17" | precision |
| main | mariadb | BIGINT UNSIGNED | 18446744073709551615 | toolbox | "MTg0NDY3NDQwNzM3MDk1NTE2MTU=" | structure |
| main | mariadb | BIGINT UNSIGNED | 18446744073709551615 | pandas_md | "1.84467e+19" | precision |
| main | mariadb | DECIMAL(65,30) | 0.1234567890123456789 | pandas_json | "0.123456789" | precision |
| main | mariadb | DECIMAL(65,30) | 0.1234567890123456789 | pandas_md | "0.123457" | precision |
| main | mariadb | DECIMAL(65,30) | 0.1234567890123456789 | csv | "0.1234567890123456" | precision |
| main | mariadb | DECIMAL(65,30) | 12345678901234567890.123456789 | pandas_json | "1.23456789e+19" | precision |
| main | mariadb | DECIMAL(65,30) | 12345678901234567890.123456789 | pandas_md | "1.23457e+19" | precision |
| main | mariadb | DECIMAL(65,30) | 12345678901234567890.123456789 | csv | "1.2345678901234567e+19" | precision |
| main | mariadb | DECIMAL(65,30) | 1234567890123456789 | pandas_json | "1.23456789e+18" | precision |
| main | mariadb | DECIMAL(65,30) | 1234567890123456789 | pandas_md | "1.23457e+18" | precision |
| main | mariadb | DECIMAL(65,30) | 1234567890123456789 | csv | "1.2345678901234568e+18" | precision |
| main | mariadb | DECIMAL(65,30) | 0.000000000001 | pandas_json | "0.0" | precision |
| main | mariadb | DOUBLE | 0.30000000000000004 | pandas_json | "0.3" | precision |
| main | mariadb | DOUBLE | 0.30000000000000004 | pandas_md | "0.3" | precision |
| main | mariadb | DOUBLE | 0.30000000000000004 | csv | "0.3" | precision |
| main | mariadb | DOUBLE | 1.7976931348623157e+308 | pandas_json | "1.797693135e+308" | precision |
| main | mariadb | DOUBLE | 1.7976931348623157e+308 | pandas_md | "1.79769e+308" | precision |
| main | mariadb | FLOAT | 16777216 | toolbox | "16777200" | precision |
| main | mariadb | FLOAT | 16777216 | dbhub | "16777200" | precision |
| main | mariadb | FLOAT | 16777216 | dbjson | "16777200" | precision |
| main | mariadb | FLOAT | 16777216 | pandas_json | "16777200.0" | precision |
| main | mariadb | FLOAT | 16777216 | pandas_md | "1.67772e+07" | precision |
| main | mariadb | FLOAT | 16777216 | csv | "16777200.0" | precision |
| main | mariadb | DATE | 0001-01-01 | dbhub | "1901-01-01T08:00:00.000Z" | shift |
| main | mariadb | DATETIME(6) | 2024-03-01 12:34:56 | dbhub | "2024-03-01T20:34:56.000Z" | shift |
| main | mariadb | DATETIME(6) | 2024-03-01 12:34:56.123456 | dbhub | "2024-03-01T20:34:56.123Z" | shift |
| main | mariadb | DATETIME(6) | 2024-03-01 12:34:56.123456 | pandas_json | "1709296496123" | precision |
| main | mariadb | DATETIME(6) | 2024-03-10 02:30:00 | dbhub | "2024-03-10T10:30:00.000Z" | shift |
| main | mariadb | DATETIME(6) | 9999-12-31 23:59:59.999999 | dbhub | "+010000-01-01T07:59:59.999Z" | structure |
| main | mariadb | DATETIME(6) | 9999-12-31 23:59:59.999999 | pandas_json | "253402300799999" | precision |
| main | mariadb | TIMESTAMP(6) | 2024-03-01 12:34:56+00 | dbhub | "2024-03-01T20:34:56.000Z" | shift |
| main | mariadb | TIMESTAMP(6) | 2024-03-01 12:34:56.123456+00 | dbhub | "2024-03-01T20:34:56.123Z" | shift |
| main | mariadb | TIMESTAMP(6) | 2024-03-01 12:34:56.123456+00 | pandas_json | "1709296496123" | precision |
| main | mariadb | TIME(6) | 12:34:56 | pandas_md | "45296000000 microseconds" | structure |
| main | mariadb | TIME(6) | 12:34:56.123456 | pandas_json | "45296123" | precision |
| main | mariadb | TIME(6) | 12:34:56.123456 | pandas_md | "45296123456 microseconds" | structure |
| main | mariadb | TIME(6) | 838:59:59 | pandas_md | "3020399000000 microseconds" | structure |
| main | mariadb | TIME(6) | -01:00:00 | pandas_md | "-3600000000 microseconds" | structure |
| main | mariadb | VARBINARY(16) | deadbeef | toolbox | "ޭ��" | encoding |
| main | mariadb | JSON | {"id": 9007199254740993} | dbhub | {"id": "9007199254740992"} | precision |
| main | mariadb | VARCHAR(50) | 00123 | csv | "123" | encoding |
| main | mariadb | VARCHAR(50) | NA | csv | "" | structure |
| main | mariadb | VARCHAR(50) | 1E10 | pandas_md | "1e+10" | encoding |
| main | mariadb | VARCHAR(50) | 1E10 | csv | "10000000000.0" | encoding |
| main | mariadb | VARCHAR(50) | true | csv | "True" | encoding |
| main | mariadb | VARCHAR(50) | null | csv | "" | structure |
| main | mariadb | VARCHAR(50) |   pad  | pandas_md | "pad" | encoding |
| main | mariadb | VARCHAR(50) | a\nb | pandas_md | "a" | encoding |
| main | sqlite | INTEGER | 9007199254740993 | pandas_json | "9007199254740992.0" | precision |
| main | sqlite | INTEGER | 9007199254740993 | pandas_md | "9.0072e+15" | precision |
| main | sqlite | INTEGER | 9007199254740993 | csv | "9007199254740992.0" | precision |
| main | sqlite | INTEGER | 300000000000000042 | pandas_json | "3e+17" | precision |
| main | sqlite | INTEGER | 300000000000000042 | pandas_md | "3e+17" | precision |
| main | sqlite | INTEGER | 300000000000000042 | csv | "3.0000000000000006e+17" | precision |
| main | sqlite | REAL | 0.30000000000000004 | dbjson | "0.3" | precision |
| main | sqlite | REAL | 0.30000000000000004 | pandas_json | "0.3" | precision |
| main | sqlite | REAL | 0.30000000000000004 | pandas_md | "0.3" | precision |
| main | sqlite | REAL | 0.30000000000000004 | csv | "0.3" | precision |
| main | sqlite | REAL | 1.7976931348623157e+308 | dbjson | "1.79769313486232e+308" | precision |
| main | sqlite | REAL | 1.7976931348623157e+308 | pandas_json | "1.797693135e+308" | precision |
| main | sqlite | REAL | 1.7976931348623157e+308 | pandas_md | "1.79769e+308" | precision |
| main | sqlite | REAL | Infinity | dbjson | "9.0e+999" | structure |
| main | sqlite | REAL | Infinity | pandas_json | null | structure |
| main | sqlite | REAL | -Infinity | dbjson | "-9.0e+999" | structure |
| main | sqlite | REAL | -Infinity | pandas_json | null | structure |
| main | sqlite | BLOB | 48656c6c6f | dbjson | "ello" | encoding |
| main | sqlite | BLOB | 00 | dbjson | null | structure |
| main | sqlite | TEXT | 00123 | csv | "123" | encoding |
| main | sqlite | TEXT | NA | csv | "" | structure |
| main | sqlite | TEXT | 1E10 | toolbox | "1E10" | encoding |
| main | sqlite | TEXT | 1E10 | pandas_md | "1e+10" | encoding |
| main | sqlite | TEXT | 1E10 | csv | "10000000000.0" | encoding |
| main | sqlite | TEXT | true | toolbox | true | encoding |
| main | sqlite | TEXT | true | csv | "True" | encoding |
| main | sqlite | TEXT | null | toolbox | null | structure |
| main | sqlite | TEXT | null | csv | "" | structure |
| main | sqlite | TEXT |   pad  | pandas_md | "pad" | encoding |
| main | sqlite | TEXT | a\nb | pandas_md | "a" | encoding |
| main | sqlite | TEXT | a\x00b | dbhub | "a" | encoding |
| main | sqlite | TEXT | a\x00b | csv | "a" | encoding |
| east | postgres | date | infinity | toolbox | "1" | structure |
| east | postgres | date | infinity | csv | "inf" | structure |
| east | postgres | timestamp | 2024-03-01 12:34:56.123456 | pandas_json | "1709296496123" | precision |
| east | postgres | timestamp | 9999-12-31 23:59:59.999999 | pandas_json | "253402300799999" | precision |
| east | postgres | timestamptz | 2024-03-01 12:34:56.123456+00 | pandas_json | "1709296496123" | precision |
| east | postgres | timestamptz | 1880-01-01 00:00:00+00 | toolbox | "1880-01-01T00:53:28+00:53" | shift |
| east | mariadb | DATE | 2024-03-01 | dbhub | "2024-02-29T23:00:00.000Z" | shift |
| east | mariadb | DATE | 1969-12-31 | dbhub | "1969-12-30T23:00:00.000Z" | shift |
| east | mariadb | DATE | 0001-01-01 | dbhub | "1900-12-31T23:00:00.000Z" | shift |
| east | mariadb | DATE | 9999-12-31 | dbhub | "9999-12-30T23:00:00.000Z" | shift |
| east | mariadb | DATETIME(6) | 2024-03-01 12:34:56 | dbhub | "2024-03-01T11:34:56.000Z" | shift |
| east | mariadb | DATETIME(6) | 2024-03-01 12:34:56.123456 | dbhub | "2024-03-01T11:34:56.123Z" | shift |
| east | mariadb | DATETIME(6) | 2024-03-01 12:34:56.123456 | pandas_json | "1709296496123" | precision |
| east | mariadb | DATETIME(6) | 2024-03-10 02:30:00 | dbhub | "2024-03-10T01:30:00.000Z" | shift |
| east | mariadb | DATETIME(6) | 9999-12-31 23:59:59.999999 | dbhub | "9999-12-31T22:59:59.999Z" | shift |
| east | mariadb | DATETIME(6) | 9999-12-31 23:59:59.999999 | pandas_json | "253402300799999" | precision |
| east | mariadb | TIMESTAMP(6) | 2024-03-01 12:34:56+00 | dbhub | "2024-03-01T11:34:56.000Z" | shift |
| east | mariadb | TIMESTAMP(6) | 2024-03-01 12:34:56.123456+00 | dbhub | "2024-03-01T11:34:56.123Z" | shift |
| east | mariadb | TIMESTAMP(6) | 2024-03-01 12:34:56.123456+00 | pandas_json | "1709296496123" | precision |
| east | mariadb | TIME(6) | 12:34:56 | pandas_md | "45296000000 microseconds" | structure |
| east | mariadb | TIME(6) | 12:34:56.123456 | pandas_json | "45296123" | precision |
| east | mariadb | TIME(6) | 12:34:56.123456 | pandas_md | "45296123456 microseconds" | structure |
| east | mariadb | TIME(6) | 838:59:59 | pandas_md | "3020399000000 microseconds" | structure |
| east | mariadb | TIME(6) | -01:00:00 | pandas_md | "-3600000000 microseconds" | structure |
