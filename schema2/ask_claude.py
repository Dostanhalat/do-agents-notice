"""Asks the second schema test through Claude Code (claude -p) instead of an API key.

    python3 ask_claude.py --limit 4         small test
    python3 ask_claude.py --workers 4       full run, safe to stop and restart
    python3 ask_claude.py --set even_ids    the control questions in even_ids instead

Same questions, prompts, order and system prompt as ask.py. Every question is a new session in an empty folder
with no tools, no settings, no project files and no memory. Uses the plan's limits, so it stops when they are reached.
"""
import argparse, json, os, random, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(1, os.path.join(ROOT, "..", "part3"))
from columns import prompt
from patterns import SYSTEM

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="claude-sonnet-5-6")
ap.add_argument("--effort", default="medium")
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--workers", type=int, default=4)
ap.add_argument("--set", default="", help="folder with its own questions.jsonl and predictions.json")
A = ap.parse_args()
HERE = os.path.join(ROOT, A.set)

if any(v is None for v in json.load(open(os.path.join(HERE, "predictions.json"))).values()):
    sys.exit("Fill in predictions.json first.")
Q = [json.loads(l) for l in open(os.path.join(HERE, "questions.jsonl"))]
main = [(q, v, arm) for q in Q for v in q["output"] for arm in ("types", "ranges")]
random.Random(11).shuffle(main)
rows = [] if A.set else [(q, v, "none") for q in Q for v in q["output"]]
random.Random(12).shuffle(rows)
jobs = [(f"{q['qid']}|{v}|{arm}", prompt(q, v, arm)) for q, v, arm in main + rows]
path = os.path.join(HERE, "answers", A.model + ".jsonl")
done = {json.loads(l)["job"] for l in open(path)} if os.path.exists(path) else set()
todo = [j for j in jobs if j[0] not in done]
EMPTY = tempfile.mkdtemp(prefix="study-")
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "CLAUDE"))}
CMD = ["claude", "-p", "--model", A.model, "--effort", A.effort, "--system-prompt", SYSTEM, "--tools", "", "--safe-mode",
       "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--output-format", "json"]
lock, state = threading.Lock(), {"n": 0, "stop": None, "bad": 0}


def say(*a):
    print(time.strftime("%H:%M"), *a, flush=True)


def ask(user):
    r = subprocess.run(CMD, input=user, capture_output=True, text=True, cwd=EMPTY, env=ENV, timeout=240)
    try:
        o = json.loads(r.stdout)
    except ValueError:
        raise RuntimeError((r.stderr or r.stdout)[-300:])
    if o.get("is_error") or r.returncode:
        raise RuntimeError(str(o.get("result") or o)[:300])
    used = [m for m, u in o.get("modelUsage", {}).items() if u.get("outputTokens")]
    if not any(m.startswith(A.model) for m in used):
        state["stop"] = f"another model answered: {used}"
        raise RuntimeError(state["stop"])
    return o, used


def work(item):
    job, user = item
    for attempt in range(3):
        if state["stop"]:
            return item
        try:
            o, used = ask(user)
        except Exception as e:
            msg = str(e)
            if "limit" in msg.lower() or "log in" in msg.lower() or "login" in msg.lower():
                state["stop"] = state["stop"] or msg
                return item
            state["bad"] += 1
            if state["bad"] <= 5:
                say("problem:", msg[:200])
            time.sleep(5 * 2 ** attempt)
            continue
        u = o.get("usage", {})
        line = {"job": job, "model": A.model, "effort": A.effort, "used": used, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "text": o.get("result", ""),
                "in": sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")), "out": u.get("output_tokens", 0)}
        with lock:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
            f.flush()
            state["n"] += 1
            if state["n"] % 25 == 0:
                say(f"{len(done) + state['n']} of {len(jobs)}")
        return None
    return item


say(f"{len(done)} saved already, {len(todo)} to ask, {A.model}, effort {A.effort}")
if A.limit:
    todo = todo[:A.limit]
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "a") as f, ThreadPoolExecutor(A.workers) as pool:
    left = [x for x in pool.map(work, todo) if x]
if state["stop"]:
    say("stopped:", state["stop"])
say(f"finished: saved {state['n']}, still missing {len(left)}, {len(done) + state['n']} of {len(jobs)} in total")
