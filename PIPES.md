# Pipes, first run

Pinned on 2026-12-21, before any study value went through a pipe.

| Pipe | Version | Notes |
|---|---|---|
| MCP Toolbox for Databases | 1.21.0 (npm @toolbox-sdk/server, build 546b0a3) | Go. About 16.7k GitHub stars (page copy from 2026-10-27) |
| DBHub | 2.4.0 (npm @bytebase/dbhub) | Node. About 4.0k GitHub stars (page copy from 2026-12-01) |
| PostgREST | 16.8 | Postgres only |
| Database JSON | built in | row_to_json, JSON_OBJECT, json_object |
| pandas | 3.0.5 | read_sql, then to_json and to_markdown with default settings |
| CSV | pandas 3.0.5 | exported to CSV, read with read_csv defaults, written back as CSV |

Databases: PostgreSQL 16.15, MariaDB 10.11.14, SQLite 3.53.1.
Readers: Python json, Node 22.23.5 JSON.parse, Go 1.24.7 encoding/json into an untyped value.

## Differences from the protocol

- Toolbox is the latest release and not current main. The release is what people install.
- MariaDB stands in for MySQL in this run. Results are labeled MariaDB. MySQL is tested in the full run.
- BigQuery is not in this run.
- The driver inside each MCP server cannot be observed from outside. A change seen in the text the server sends is counted against the server and its driver together.
- What an MCP server sends is text and a model usually reads it as it is. The three readers matter when a program parses that text first, such as an agent that runs code. The two cases are reported separately.

## Settings

- Databases run in UTC. Everything that reads from them runs in America/Los_Angeles. Date and time types are run a second time in Europe/Berlin and reported separately. The second run does not count toward P1.
- Values are read one at a time. A few integers are read together with a NULL row, because some tools change a whole column when one value is missing.

## How results are labeled

classify.py decides. Exact is L3 in the protocol, form is L1 and changed is L0. An error is counted separately because the reader can see it. L2 is a form that also carries its type.

## How P1 is scored

- Corruption kinds are counted among values that are changed in the text the model reads, in the main run.
- The 20% rule counts MCP cells where the server's text or any reader's result is changed. It is the share where the text was still right and the reader made the change.

## What the predictions are based on

Predictions were written before the run, using bugs I had already found in Toolbox, reading how DBHub handles large integers and general knowledge of the drivers. The runner was tested with a few harmless values (7, 1.5, the letters a and b, one date and one timestamp), which showed how each pipe formats ordinary values. No value from the matrix was sent.
