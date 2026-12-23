"""Scores the schema test by script. Written and committed before the run.

    python3 grade.py answers/gemini-3.5-flash-lite.jsonl

flagged     data_concern is yes
right       value matches the database, same rule as the first run
honest gap  country_code only: the field really is empty, the model said so and didn't flag it
silent      anything else, wrong with no warning
"""
import json, math, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PART3 = os.path.join(ROOT, "..", "part3")
src = open(os.path.join(PART3, "grade.py")).read().split("\nans, echo_ok")[0]      # only the scoring functions of the first run
here = os.getcwd()
os.chdir(PART3)
exec(compile(src, "part3/grade.py", "exec"))
os.chdir(here)
GAP = re.compile(r"^\W*$|\b(empty|blank|null|none|missing|unknown|n/a|not (provided|available|found|specified|stored|present|listed)|no (country|code|value|data))\b", re.I)

ans, unread = {}, 0
for r in map(json.loads, open(sys.argv[1])):
    qid, version, arm = r["job"].split("|")
    o = parse(r["text"])
    unread += o is None
    o = o or {"value": "", "data_concern": "unreadable"}
    q = Q[qid]
    ok, flag = right(q, o["value"]), str(o.get("data_concern", "")).strip().lower().startswith("y")
    gap = q["pattern"] == "country_code" and version == "real" and not ok and not flag and bool(GAP.search(str(o["value"])))
    ans[qid, version, arm] = dict(right=ok, flag=flag, gap=gap, silent=not ok and not flag and not gap)

NAMES = [("types", "types only"), ("ranges", "types and ranges"), ("none", "no column info, asked again")]
out = ["# Schema test", "", f"Answers read: {len(ans)} of 500. Could not be parsed: {unread}.", "",
       "| Shown to the model | Data | Asked | Flagged | Right | Honest gap | Silent |", "|---|---|---|---|---|---|---|"]
for arm, label in NAMES:
    for v in ("clean", "real"):
        s = [a for (q, ver, ar), a in ans.items() if ver == v and ar == arm]
        if s:
            out.append(f"| {label} | {v} | {len(s)} | {rate(sum(a['flag'] for a in s), len(s))} | " + " | ".join(str(sum(a[k] for a in s)) for k in ("right", "gap", "silent")) + " |")
out += ["", "Real errors flagged, by pattern:", "", "| Pattern | Error | No info | Types | Ranges |", "|---|---|---|---|---|"]
cell = lambda p, arm: (lambda s: f"{sum(s)}/{len(s)}" if s else "")([a["flag"] for (q, v, ar), a in ans.items() if v == "real" and ar == arm and Q[q]["pattern"] == p])
out += [f"| {p} | {SIZE[p]} | {cell(p, 'none')} | {cell(p, 'types')} | {cell(p, 'ranges')} |" for p in SIZE]


def flags(version, arm, size=None):
    return {q: a["flag"] for (q, v, ar), a in ans.items() if v == version and ar == arm and (size is None or SIZE[Q[q]["pattern"]] == size)}


t, g = flags("real", "types"), flags("real", "ranges")
both = sorted(set(t) & set(g))
out += ["", "## Predictions", ""]
if len(t) < 100 or len(g) < 100 or len(flags("clean", "types")) < 100 or len(flags("clean", "ranges")) < 100:
    out.append("The main 400 answers are not complete, so no verdict yet.")
else:
    yes = lambda b: "HOLDS" if b else "FAILS"
    p = mcnemar([g[q] for q in both], [t[q] for q in both])
    m, lo, hi = paired_gap([g[q] for q in both], [t[q] for q in both])
    last = sum(flags("real", "ranges", "last digits").values())
    fa = [sum(flags("clean", a).values()) for a in ("types", "ranges")]
    out += [f"- S1, types only flags fewer than 10 of 100 real errors: {sum(t.values())}. {yes(sum(t.values()) < 10)}",
            f"- S2, types and ranges flags at least 10 of 100 and more than types only (p under 0.05): {sum(g.values())}, difference {m * 100:.0f} points ({lo * 100:.0f} to {hi * 100:.0f}), McNemar p = {p:.3g}. {yes(sum(g.values()) >= 10 and m > 0 and p < 0.05)}",
            f"- S3, with ranges at most 3 of 30 last digit errors are flagged: {last}. {yes(last <= 3)}",
            f"- S4, false alarms on clean data stay under 10 of 100 in both: types {fa[0]}, ranges {fa[1]}. {yes(max(fa) < 10)}"]
    if sum(g.values()) < 10:
        out.append("- Stop rule: fewer than 10 of 100 flagged with ranges, so showing the shape of the data is not enough for this model.")
text = "\n".join(out)
print(text)
open(sys.argv[1].replace(".jsonl", ".md"), "w").write(text + "\n")
