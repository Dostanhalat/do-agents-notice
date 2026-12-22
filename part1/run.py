"""Send every value through every pipe and record what comes out.

    python run.py --zone main        all values
    python run.py --zone east        date and time types only, reported separately
    python run.py --smoke            harmless values, checks the runner itself

Writes results/<zone>.jsonl (raw and parsed) and results/args.jsonl.
"""
import argparse, csv, io, json, os, subprocess, sys, time, urllib.request, warnings
import matrix as M
from classify import Num, classify, loads

ap = argparse.ArgumentParser()
ap.add_argument("--zone", default="main")
ap.add_argument("--smoke", action="store_true")
A = ap.parse_args()
os.environ["TZ"] = M.ZONES[A.zone]
time.tzset()
warnings.filterwarnings("ignore")

import pandas as pd, psycopg, pymysql, sqlite3   # after TZ is set
from mcpraw import Server

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.environ.get("STUDY_BIN", os.path.join(HERE, "..", "node_modules", ".bin"))
PGRST = os.environ.get("STUDY_POSTGREST", os.path.join(HERE, "..", "p16", "postgrest"))
LITE = os.path.join(HERE, "study.db")
PW = os.environ["STUDY_DB_PASSWORD"]
if A.smoke:
    M.DBS = {
        "postgres": [("bigint", "int", M.same(["7"])), ("date", "date", M.same(["2020-05-06"])),
                     ("text", "text", M.same(["b"])), ("numeric", "dec", M.same(["1.5"])),
                     ("bytea", "bytes", [("'\\x61'", "61")]), ("bigint", "int_null", M.same(["7"])),
                     ("timestamptz", "tstz", M.same(["2020-05-06 01:02:03+00"])), ("int[]", "array", [("'{4}'", "[4]")])],
        "mariadb": [("BIGINT", "int", M.same(["7"])), ("DATE", "date", M.same(["2020-05-06"])),
                    ("VARCHAR(50)", "text", M.same(["b"])), ("DECIMAL(65,30)", "dec", M.same(["1.5"])),
                    ("VARBINARY(16)", "bytes", [("X'61'", "61")]), ("BIGINT", "int_null", M.same(["7"]))],
        "sqlite": [("INTEGER", "int", [("7", "7")]), ("TEXT", "text", M.same(["b"])), ("REAL", "float", [("1.5", "1.5")]),
                   ("BLOB", "bytes", [("X'61'", "61")]), ("INTEGER", "int_null", [("7", "7")])]}
    M.ARGS = ["7", "1.5"]

if os.path.exists(LITE):
    os.remove(LITE)
PG = psycopg.connect(host="127.0.0.1", user="dan", password=PW, dbname="dan", autocommit=True)
PG.execute("set timezone='UTC'")
MY = pymysql.connect(host="127.0.0.1", user="dan", password=PW, database="dan", autocommit=True, charset="utf8mb4")
SL = sqlite3.connect(LITE, isolation_level=None)


def sql(db, s):
    if db == "postgres":
        c = PG.execute(s)
        return c.fetchall() if c.description else None
    c = MY.cursor() if db == "mariadb" else SL
    r = c.execute(s)
    return (c if db == "mariadb" else r).fetchall()


SHOW = {"postgres": "v::text", "mariadb": "CAST(v AS CHAR)", "sqlite": "CAST(v AS TEXT)"}


def load():
    sql("mariadb", "SET time_zone='+00:00'")
    for db, groups in M.DBS.items():
        for g, (typ, fam, vals) in enumerate(groups):
            t = f"m{g:02d}"
            sql(db, f"DROP TABLE IF EXISTS {t}")
            null = " NULL DEFAULT NULL" if db == "mariadb" else ""
            sql(db, f"CREATE TABLE {t} (id INT PRIMARY KEY, v {typ}{null})")
            for i, (lit, _) in enumerate(vals, 1):
                sql(db, f"INSERT INTO {t} VALUES ({i}, {lit})")
            if fam == "int_null":
                sql(db, f"INSERT INTO {t} VALUES (99, NULL)")
            for i, (_, truth) in enumerate(vals, 1):         # the literal must really be in the database
                if fam in ("bytes",):
                    f = {"postgres": "encode(v,'hex')", "mariadb": "LOWER(HEX(v))", "sqlite": "LOWER(HEX(v))"}[db]
                elif fam == "bits" and db == "mariadb":
                    f = "BIN(v+0)"
                elif truth and "\x00" in truth:
                    f = "v"
                else:
                    f = SHOW[db]
                got = sql(db, f"SELECT {f} FROM {t} WHERE id={i}")[0][0]
                norm = truth
                ok = got == norm or (got is not None and truth is not None and
                                     classify(got, truth, fam, True)[0] in ("exact", "form"))
                if not ok:
                    print("SETUP CHECK", db, typ, repr(truth), "is stored as", repr(got))


def server_specs():
    B = lambda n: os.path.join(BIN, n)
    tz = {"TZ": os.environ["TZ"]}
    return {
        ("toolbox", "postgres"): ([B("toolbox"), "--prebuilt", "postgres", "--stdio"],
            {**tz, "POSTGRES_HOST": "127.0.0.1", "POSTGRES_PORT": "5432", "POSTGRES_DATABASE": "dan", "POSTGRES_USER": "dan", "POSTGRES_PASSWORD": PW}),
        ("toolbox", "mariadb"): ([B("toolbox"), "--prebuilt", "mysql", "--stdio"],
            {**tz, "MYSQL_HOST": "127.0.0.1", "MYSQL_PORT": "3306", "MYSQL_DATABASE": "dan", "MYSQL_USER": "dan", "MYSQL_PASSWORD": PW}),
        ("toolbox", "sqlite"): ([B("toolbox"), "--prebuilt", "sqlite", "--stdio"], {**tz, "SQLITE_DATABASE": LITE}),
        ("dbhub", "postgres"): ([B("dbhub"), "--transport", "stdio", "--dsn", f"postgres://dan:{PW}@127.0.0.1:5432/dan?sslmode=disable"], tz),
        ("dbhub", "mariadb"): ([B("dbhub"), "--transport", "stdio", "--dsn", f"mariadb://dan:{PW}@127.0.0.1:3306/dan?sslmode=disable"], tz),
        ("dbhub", "sqlite"): ([B("dbhub"), "--transport", "stdio", "--dsn", f"sqlite:///{LITE}"], tz)}


class PipeError(Exception):
    pass


def pick(obj, pipe):
    """The value of column v out of a parsed reply."""
    if pipe == "dbhub":
        obj = obj["data"]["statements"][0]["rows"]
    if isinstance(obj, list):
        obj = obj[0]
    return obj["v"]


SERVERS = {}


def read(pipe, db, t, i, fam):
    """Returns (raw reply, JSON text or None, value as it arrived)."""
    where = f"id IN ({i},99)" if fam == "int_null" else f"id={i}"
    q = f"SELECT v FROM {t} WHERE {where} ORDER BY id"
    if pipe in ("toolbox", "dbhub"):
        s = SERVERS[pipe, db]
        line, msg = s.call("tools/call", {"name": "execute_sql", "arguments": {"sql": q}})
        raw = line.decode("utf-8", "replace")
        if "error" in msg or msg["result"].get("isError"):
            raise PipeError(raw)
        text = msg["result"]["content"][0]["text"]
    elif pipe == "postgrest":
        u = f"http://127.0.0.1:3111/{t}?select=v&id=" + (f"in.({i},99)&order=id" if fam == "int_null" else f"eq.{i}")
        try:
            raw = text = urllib.request.urlopen(u).read().decode()
        except urllib.error.HTTPError as e:
            raise PipeError(e.read().decode())
    elif pipe == "dbjson":
        f = {"postgres": "row_to_json(x)::text", "mariadb": "JSON_OBJECT('v', v)", "sqlite": "json_object('v', v)"}[db]
        src = f"(SELECT v FROM {t} WHERE id={i}) x" if db == "postgres" else f"{t} WHERE id={i}"
        raw = text = sql(db, f"SELECT {f} FROM {src}")[0][0]
        if isinstance(text, bytes):
            raw = text = text.decode()
    else:
        con = {"postgres": PG, "mariadb": MY, "sqlite": SL}[db]
        if pipe == "csv":
            if db == "postgres":
                with PG.cursor().copy(f"COPY ({q}) TO STDOUT (FORMAT csv, HEADER)") as cp:
                    out = b"".join(bytes(b) for b in cp).decode()
            else:
                buf = io.StringIO()
                w = csv.writer(buf)
                w.writerow(["v"])
                w.writerows(sql(db, q))
                out = buf.getvalue()
            df = pd.read_csv(io.StringIO(out), skip_blank_lines=False)
            raw = df.to_csv(index=False)
            rows = list(csv.reader(io.StringIO(raw)))
            v = rows[1][0] if rows[1] else ""
            return out + "\n=>\n" + raw, None, v
        df = pd.read_sql(q, con)
        if pipe == "pandas_json":
            raw = text = df.to_json(orient="records", force_ascii=False)
        else:
            raw = df.to_markdown(index=False)
            body = raw.split("\n", 2)[2] if raw.count("\n") >= 2 else ""
            cell = body.split("|\n|")[0].strip()
            cell = cell[1:] if cell.startswith("|") else cell
            cell = cell[:-1] if cell.endswith("|") else cell
            return raw, None, cell.strip()
    return raw, text, pick(loads(text), pipe)


def through(program, texts):
    r = subprocess.run(program, input="\n".join(json.dumps(t) for t in texts), capture_output=True, text=True)
    return r.stdout.split("\n")[:len(texts)]


def main():
    load()
    conf = os.path.join(HERE, "postgrest.conf")
    with open(conf, "w") as f:
        f.write(f'db-uri = "postgres://dan:{PW}@127.0.0.1:5432/dan"\ndb-schemas = "public"\ndb-anon-role = "dan"\nserver-port = 3111\n')
    rest = subprocess.Popen([PGRST, conf], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3)
    for k, (cmd, env) in server_specs().items():
        SERVERS[k] = Server(cmd, env)
    out = []
    for db, t, typ, fam, i, lit, truth in M.cells():
        if A.zone == "east" and fam not in ("date", "ts", "tstz", "time"):
            continue
        for pipe in M.PIPES[db]:
            r = {"zone": A.zone, "db": db, "type": typ, "fam": fam, "row": i, "truth": truth, "pipe": pipe}
            try:
                raw, text, got = read(pipe, db, t, i, fam)
                r.update(raw=raw, text=text, got=got, number=isinstance(got, Num))
                r["wire"], r["kind"] = classify(got, truth, fam, text is None)
                if r["wire"] == "form" and pipe in ("toolbox", "dbhub") and typ.lower() in raw.lower().split("select")[0]:
                    r["typed"] = True
            except Exception as e:
                r.update(raw=f"{type(e).__name__}: {e}"[:2000], text=None, got=None, wire="error", kind="")
            out.append(r)
    has = [r for r in out if r["text"] is not None]
    texts = [r["text"] for r in has]
    py = []
    for t in texts:
        try:
            py.append(json.dumps(json.loads(t)))
        except ValueError:
            py.append("ERROR")
    for name, res in (("python", py), ("node", through(["node", os.path.join(HERE, "readers.js")], texts)),
                      ("go", through([os.path.join(HERE, "readgo", "readgo")], texts))):
        for r, line in zip(has, res):
            if line == "ERROR":
                r[name] = "error"
                continue
            v = pick(loads(line), r["pipe"])
            r[name + "_got"] = v
            r[name] = classify(v, r["truth"], r["fam"], False)[0]
            if r[name] == "changed":
                r[name + "_kind"] = classify(v, r["truth"], r["fam"], False)[1]
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    name = "smoke" if A.smoke else A.zone
    with open(os.path.join(HERE, "results", name + ".jsonl"), "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    for s in SERVERS.values():
        s.close()
    rest.kill()
    if A.smoke:
        for r in out:
            print(r["db"], r["type"], r["fam"], r["pipe"], r["wire"], repr(r["got"])[:50], [r.get(x) for x in M.READERS], "" if r["wire"] != "error" else r["raw"][:150])
    if A.zone == "main":
        arguments(name)


def arguments(name):
    """The other direction: exact numbers sent as tool arguments, and what the database says it received."""
    q = {"i": "SELECT CAST($1 AS bigint)::text AS v", "f": "SELECT CAST($1 AS double precision)::text AS v",
         "s": "SELECT CAST($1 AS numeric)::text AS v"}
    kinds = {"i": "integer", "f": "float", "s": "string"}
    y = f"kind: source\nname: pg\ntype: postgres\nhost: 127.0.0.1\nport: 5432\ndatabase: dan\nuser: dan\npassword: {PW}\n"
    for k in q:
        y += f"---\nkind: tool\nname: echo_{k}\ntype: postgres-sql\nsource: pg\ndescription: echo\nstatement: {q[k]}\nparameters:\n  - name: x\n    type: {kinds[k]}\n    description: x\n"
    open(os.path.join(HERE, "args-toolbox.yaml"), "w").write(y)
    d = f'[[sources]]\nid = "pg"\ndsn = "postgres://dan:{PW}@127.0.0.1:5432/dan?sslmode=disable"\n'
    for k in q:
        d += f'\n[[tools]]\nname = "echo_{k}"\ndescription = "echo"\nsource = "pg"\nstatement = "{q[k]}"\n[[tools.parameters]]\nname = "x"\ntype = "{kinds[k]}"\ndescription = "x"\n'
    open(os.path.join(HERE, "args-dbhub.toml"), "w").write(d)
    specs = {"toolbox": [os.path.join(BIN, "toolbox"), "--config", os.path.join(HERE, "args-toolbox.yaml"), "--stdio"],
             "dbhub": [os.path.join(BIN, "dbhub"), "--transport", "stdio", "--config", os.path.join(HERE, "args-dbhub.toml")]}
    out = []
    for pipe, cmd in specs.items():
        s = Server(cmd)
        for v in M.ARGS:
            for k in "ifs":
                if k == "i" and "." in v:
                    continue
                arg = json.dumps(v) if k == "s" else v
                line, msg = s.call("tools/call", None, raw_params=f'{{"name":"echo_{k}","arguments":{{"x":{arg}}}}}')
                r = {"pipe": pipe, "param": kinds[k], "sent": v, "raw": line.decode()}
                try:
                    if msg["result"].get("isError"):
                        raise PipeError
                    r["got"] = pick(loads(msg["result"]["content"][0]["text"]), pipe)
                    r["result"], r["kind"] = classify(r["got"], v, "dec", False)
                except Exception:
                    r["got"], r["result"] = None, "error"
                out.append(r)
        s.close()
    with open(os.path.join(HERE, "results", "args.jsonl" if name != "smoke" else "args-smoke.jsonl"), "w") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    if A.smoke:
        for r in out:
            print(r["pipe"], r["param"], r["sent"], r["got"], r["result"], r["raw"][:200] if r["result"] == "error" else "")


main()
