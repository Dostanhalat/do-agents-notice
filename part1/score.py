"""Turns results into the numbers the protocol asks for. Written before the run.

    python score.py
"""
import csv, json, os
from collections import Counter, defaultdict
import matrix as M

MCP = {"toolbox", "dbhub"}


def rows(name):
    p = os.path.join("results", name + ".jsonl")
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def show(v):
    return "NULL" if v is None else v.encode("unicode_escape").decode()


main, east, args = rows("main"), rows("east"), rows("args")
out = ["# Results, Part 1 first run", ""]

out += ["## What the model reads", "", "| Pipe | Values | Exact | Other form | Changed | Error |", "|---|---|---|---|---|---|"]
for p in M.PIPES["postgres"]:
    c = Counter(r["wire"] for r in main if r["pipe"] == p)
    out.append(f"| {p} | {sum(c.values())} | {c['exact']} | {c['form']} | {c['changed']} | {c['error']} |")

out += ["", "## If a program parses the text first (changed values)", "", "| Pipe | As sent | Python | Node | Go |", "|---|---|---|---|---|"]
for p in M.PIPES["postgres"]:
    if p in M.JSON_PIPES:
        s = [r for r in main if r["pipe"] == p]
        out.append(f"| {p} | " + " | ".join(str(sum(r.get(k) == "changed" for r in s)) for k in ("wire", *M.READERS)) + " |")

kinds = defaultdict(Counter)
for r in main:
    if r["wire"] == "changed":
        kinds[r["kind"]][r["pipe"]] += 1
out += ["", "## Kind of change by pipe", "", "| Kind | " + " | ".join(M.PIPES["postgres"]) + " |", "|---" * 8 + "|"]
for k in ("encoding", "shift", "sign", "precision", "structure"):
    out.append(f"| {k} | " + " | ".join(str(kinds[k][p]) for p in M.PIPES["postgres"]) + " |")

wide = [k for k in kinds if sum(p not in MCP for p in kinds[k]) >= 2]
any_change = [r for r in main if r["pipe"] in MCP and (r["wire"] == "changed" or any(r.get(n) == "changed" for n in M.READERS))]
at_reader = [r for r in any_change if r["wire"] != "changed"]
share = len(at_reader) / len(any_change) if any_change else 0
p1 = len(wide) >= 3 and share >= 0.2
out += ["", "## P1", "", f"Kinds found in at least 2 pipes that are not MCP: {len(wide)} ({', '.join(sorted(wide)) or 'none'}). Needed: 3.",
        f"Changed MCP cells that first change at the reader: {len(at_reader)} of {len(any_change)} ({share:.0%}). Needed: 20%.",
        f"P1: {'holds' if p1 else 'fails'}."]

bad = [r for r in args if r["result"] == "changed"]
out += ["", "## P7, arguments going in", "", "| Pipe | Parameter | Sent | Received | Result |", "|---|---|---|---|---|"]
out += [f"| {r['pipe']} | {r['param']} | {r['sent']} | {r['got']} | {r['result']} |" for r in args]
out.append(f"\nChanged: {len(bad)} of {len(args)}. P7: {'holds' if bad else 'fails'}.")

pred = {(p["zone"], p["database"], p["type"], p["family"], p["row"], p["pipe"]): p for p in csv.DictReader(open("predictions.csv"))}
hit, miss, total = Counter(), [], Counter()
for r in main + east:
    p = pred[r["zone"], r["db"], r["type"], r["fam"], str(r["row"]), r["pipe"]]
    for k in ("wire", *M.READERS):
        if not p[k] or (k != "wire" and r["wire"] == "error"):
            continue
        total[k] += 1
        if p[k] == r.get(k):
            hit[k] += 1
        elif k == "wire":
            miss.append((r, p[k]))
out += ["", "## P8, predictions", ""] + [f"{k}: {hit[k]} of {total[k]} right ({hit[k] / total[k]:.0%})" for k in total]
out += ["", "Misses in what the model reads:", "", "| Zone | Database | Type | Value | Pipe | Predicted | Got | Arrived as |", "|---|---|---|---|---|---|---|---|"]
for r, p in miss:
    got = r["raw"][:80] if r["wire"] == "error" else json.dumps(r["got"], ensure_ascii=False)[:80]
    out.append(f"| {r['zone']} | {r['db']} | {r['type']} | {show(r['truth'])[:40]} | {r['pipe']} | {p} | {r['wire']} | {got.replace('|', '/').replace(chr(10), ' ')} |")

out += ["", "## Every changed value the model would read", "", "| Zone | Database | Type | In the database | Pipe | Arrived as | Kind |", "|---|---|---|---|---|---|---|"]
for r in main + east:
    if r["wire"] == "changed":
        g = json.dumps(r["got"], ensure_ascii=False)[:80].replace("|", "/")
        out.append(f"| {r['zone']} | {r['db']} | {r['type']} | {show(r['truth'])[:45]} | {r['pipe']} | {g} | {r['kind']} |")
open("RESULTS.md", "w").write("\n".join(out) + "\n")
print("\n".join(out[:out.index("Misses in what the model reads:")]))
