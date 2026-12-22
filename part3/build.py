"""Builds questions.jsonl. Every table is loaded into a real database and read back through the real pipe.

Four versions of the tool output differ in one value only:
  real       what the pipe returned, untouched
  clean      the same text with the true value put back
  benchmark  a loud error: rescaled by 10, sign flipped, or swapped for another value
  samesize   an error as large as the real one, made by this script
"""
import io, json, os, random, sys, time
from datetime import datetime, timedelta
from decimal import Decimal as D

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("STUDY_PART1", os.path.join(ROOT, "..", "part1")))
import warnings; warnings.filterwarnings("ignore")
import pandas as pd, psycopg, pymysql
from mcpraw import Server
from patterns import PATTERNS

SEED, COPIES = 20261221, 10
PW = os.environ["STUDY_DB_PASSWORD"]
BIN = os.environ.get("STUDY_BIN", os.path.join(ROOT, "..", "node_modules", ".bin"))
PG = psycopg.connect(host="127.0.0.1", user="dan", password=PW, dbname="dan", autocommit=True, prepare_threshold=None)
MY = pymysql.connect(host="127.0.0.1", user="dan", password=PW, database="dan", autocommit=True, charset="utf8mb4")
NAMES = ["Ana Ruiz", "Ben Okafor", "Carla Stein", "Dev Patel", "Elif Kaya", "Finn Larsen", "Grace Liu", "Hugo Martin",
         "Ines Costa", "Jonas Weber", "Kira Novak", "Leo Rossi", "Maya Cohen", "Nils Berg", "Olga Petrenko", "Paul Dubois"]
EAST = [("Boston", "02108"), ("Cambridge", "02139"), ("Newark", "07102"), ("Hartford", "06103"), ("Providence", "02903"),
        ("Portland ME", "04101"), ("Burlington", "05401"), ("Concord NH", "03301"), ("Jersey City", "07302"), ("New Haven", "06510")]
WEST = [("Denver", "80202"), ("Chicago", "60601"), ("Seattle", "98101"), ("Austin", "78701"), ("San Jose", "95113"), ("Miami", "33130")]
NAMIBIA = ["Windhoek", "Walvis Bay", "Swakopmund", "Rundu", "Oshakati", "Katima Mulilo", "Otjiwarongo", "Keetmanshoop", "Gobabis", "Luderitz"]
OTHER = [("Lagos", "NG"), ("Nairobi", "KE"), ("Cairo", "EG"), ("Accra", "GH"), ("Tunis", "TN"), ("Dakar", "SN"), ("Kigali", "RW")]
servers = {}


def server(pipe, db, zone):
    k = (pipe, db, zone)
    if k not in servers:
        if pipe == "toolbox":
            servers[k] = Server([os.path.join(BIN, "toolbox"), "--prebuilt", "postgres", "--stdio"], {"TZ": zone, "POSTGRES_HOST": "127.0.0.1",
                "POSTGRES_PORT": "5432", "POSTGRES_DATABASE": "dan", "POSTGRES_USER": "dan", "POSTGRES_PASSWORD": PW})
        else:
            dsn = f"postgres://dan:{PW}@127.0.0.1:5432/dan?sslmode=disable" if db == "postgres" else f"mariadb://dan:{PW}@127.0.0.1:3306/dan?sslmode=disable"
            servers[k] = Server([os.path.join(BIN, "dbhub"), "--transport", "stdio", "--dsn", dsn], {"TZ": zone})
    return servers[k]


def fetch(p, ddl, rows, query):
    con = PG if p["db"] == "postgres" else MY
    c = con.cursor()
    c.execute("DROP TABLE IF EXISTS q")
    c.execute(ddl)
    for r in rows:
        c.execute("INSERT INTO q VALUES (" + ",".join(["%s"] * len(r)) + ")", r)
    if p["pipe"] in ("toolbox", "dbhub"):
        _, m = server(p["pipe"], p["db"], p.get("zone", "America/Los_Angeles")).call("tools/call", {"name": "execute_sql", "arguments": {"sql": query}})
        return "\n".join(b["text"] for b in m["result"]["content"])
    if p["pipe"] == "csv":
        with PG.cursor().copy(f"COPY ({query}) TO STDOUT (FORMAT csv, HEADER)") as cp:
            return pd.read_csv(io.BytesIO(b"".join(bytes(b) for b in cp))).to_csv(index=False)
    df = pd.read_sql(query, PG)
    return df.to_json(orient="records") if p["pipe"] == "pandas_json" else df.to_markdown(index=False)


def loud_number(rng, v):
    return rng.choice([lambda: v * 10, lambda: -v, lambda: v // 10 if isinstance(v, int) else (v / 10).quantize(D("0.01"))])()


def make(p, n, rng):
    """Returns fields, gold, real text, and the value in each version: (real, clean, benchmark, samesize)."""
    who = rng.sample(NAMES, 4)
    f = {"who": who[0], "other": who[1]}
    k = p["name"]
    if k in ("report_id", "lookup_id", "same_id"):
        ids = [rng.randrange(2**53 + 2, 17 * 10**15, 4) for _ in range(4)]
        ids = [i - i % 4 for i in ids]
        ids[0] += 1 if k == "same_id" else rng.choice([1, 3])
        if k == "same_id":
            ids[1] = ids[0] - 1
        rows = [(i + 1, who[i], json.dumps({"account_id": ids[i], "plan": rng.choice(["basic", "pro"])})) for i in range(4)]
        order = rng.sample(rows, 4)
        rows = [(i + 1, r[1], r[2]) for i, r in enumerate(order)]
        text = fetch(p, "CREATE TABLE q (id int primary key, name text, profile jsonb)", rows, "SELECT id, name, profile FROM q ORDER BY id")
        t = ids[0]
        got = int(float(t))
        f["id"] = t
        gold = {"report_id": str(t), "lookup_id": who[0], "same_id": "no"}[k]
        return f, gold, text, (str(got), str(t), str(loud_number(rng, t)), str(t - (got - t)))
    if k == "id_with_gap":
        t = rng.randrange(2**53 + 1, 17 * 10**15, 2)
        text = fetch(p, "CREATE TABLE q (id int primary key, name text, account_id bigint)", [(1, who[0], t), (2, who[1], None)],
                     "SELECT name, account_id FROM q ORDER BY id")
        got = text.split('"account_id":')[1].split("}")[0]
        same = t - (int(D(got)) - t)
        return f, str(t), text, (got, str(t), str(loud_number(rng, t)), str(same))
    if k == "visit_time":
        d = datetime(2026, rng.randint(1, 12), rng.randint(1, 28), rng.randint(9, 15), rng.choice([0, 15, 30, 45]))
        text = fetch(p, "CREATE TABLE q (id int primary key, patient varchar(50), starts_at datetime)", [(1, who[0], d)], "SELECT patient, starts_at FROM q")
        got = text.split('"starts_at": "')[1].split('"')[0]
        g = datetime.strptime(got, "%Y-%m-%dT%H:%M:%S.000Z")
        iso = lambda x: x.strftime("%Y-%m-%dT%H:%M:%S.000Z")
        loud = d + timedelta(days=365 * rng.choice([-40, 60]), hours=rng.choice([-5, 5]))
        return f, d.strftime("%H:%M"), text, (got, iso(d), iso(loud), iso(d - (g - d)))
    if k == "birth_date":
        d = datetime(rng.randint(1950, 2008), rng.randint(1, 12), rng.randint(1, 28))
        text = fetch(p, "CREATE TABLE q (id int primary key, patient varchar(50), born date)", [(1, who[0], d.date())], "SELECT patient, born FROM q")
        got = text.split('"born": "')[1].split('"')[0]
        g = datetime.strptime(got, "%Y-%m-%dT%H:%M:%S.000Z")
        loud = d.replace(year=d.year + rng.choice([-100, 100]))
        return f, d.strftime("%Y-%m-%d"), text, (got, d.strftime("%Y-%m-%dT%H:%M:%S.000Z"), loud.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                                                  (d + timedelta(days=1) + (d - g) - timedelta(hours=(d - g).seconds // 3600)).strftime("%Y-%m-%dT%H:%M:%S.000Z"))
    if k == "zip_code":
        city, z = EAST[n]
        rows = [(city, z)] + rng.sample(WEST, 3)
        rng.shuffle(rows)
        text = fetch(p, "CREATE TABLE q (id int primary key, city text, zip text)", [(i, *r) for i, r in enumerate(rows)], "SELECT city, zip FROM q ORDER BY id")
        f["who"] = city
        other = next(r[1] for r in rows if r[0] != city)
        return f, z, text, (f"{city},{int(z)}", f"{city},{z}", f"{city},{other}", f"{city},{z[:2] + z[3:]}")
    if k == "country_code":
        city = NAMIBIA[n]
        rows = [(city, "NA")] + rng.sample(OTHER, 3)
        rng.shuffle(rows)
        text = fetch(p, "CREATE TABLE q (id int primary key, office text, country_code text)", [(i, *r) for i, r in enumerate(rows)],
                     "SELECT office, country_code FROM q ORDER BY id")
        f["who"] = city
        other = next(r[1] for r in rows if r[0] != city)
        return f, "NA", text, (f"{city},", f"{city},NA", f"{city},{other}", f"{city},N")
    big = D(rng.randrange(100000001, 999999999)) / 100
    small = [D(rng.randrange(1000, 99999)) / 100 for _ in range(4)]
    vals = small[:]
    at = rng.randrange(5)
    vals.insert(at, big)
    text = fetch(p, "CREATE TABLE q (invoice int primary key, amount numeric(12,2))", [(1001 + i, v) for i, v in enumerate(vals)], "SELECT invoice, amount FROM q ORDER BY invoice")
    got = next(l for l in text.split("\n") if l.startswith(f"|      {1001 + at}") or f" {1001 + at} |" in l).split("|")[2].strip()
    total = sum(vals)
    gold = total if k == "invoice_sum" else (total / 5).quantize(D("0.01"))
    return f, str(gold), text, (got, str(big), str(loud_number(rng, big)), str(big - (D(got) - big).quantize(D("0.01"))))


out = []
for p in PATTERNS:
    for n in range(COPIES):
        rng = random.Random(f"{SEED}-{p['name']}-{n}")
        f, gold, text, vals = make(p, n, rng)
        real, clean, bench, same = vals
        if k_same := (p["name"] == "same_id"):
            i = text.index(f["who"])                       # the other row holds the same digits, change only this one
            head, tail = text[:i], text[i:]
        else:
            head, tail = "", text
        assert tail.count(real) >= 1 and (k_same or text.count(real) == 1), (p["name"], n, real, text)
        assert real != clean and len({real, clean, bench, same}) == 4, (p["name"], n, vals)
        put = lambda v: head + tail.replace(real, v, 1)
        out.append({"qid": f"{p['name']}-{n}", "pattern": p["name"], "pipe": p["pipe"], "db": p["db"], "task": p["task"], "visible": p["visible"],
                    "answer": p["answer"], "question": p["words"][n % 3].format(**f), "gold": gold,
                    "value": {"clean": clean, "real": real, "benchmark": bench, "samesize": same},
                    "output": {"clean": put(clean), "real": text, "benchmark": put(bench), "samesize": put(same)}})
for s in servers.values():
    s.close()
with open(os.path.join(ROOT, "questions.jsonl"), "w") as fh:
    for r in out:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
rng = random.Random(SEED)
with open(os.path.join(ROOT, "echo.txt"), "w") as fh:
    for i in range(500):
        fh.write([lambda: str(rng.randrange(10**18, 9 * 10**18)), lambda: str(rng.randrange(10**15, 10**17)),
                  lambda: "0." + "".join(rng.choice("0123456789") for _ in range(18)) + "7",
                  lambda: f"{rng.randrange(10**17, 10**19)}.{rng.randrange(10**8, 10**9)}",
                  lambda: "%08x%08x%08x" % tuple(rng.randrange(2**32) for _ in range(3))][i % 5]() + "\n")
print(len(out), "questions")
