"""Asks the questions of the second schema test.

    python3 ask.py --model gemma-4-31b-it --rpm 15 --limit 4     small test
    python3 ask.py --model gemma-4-31b-it --rpm 20 --workers 10  full run, safe to stop and restart

Order: 400 main questions (types and ranges, clean and real, shuffled together), then 200 with only the row counts.
When the free daily limit is reached it waits for the reset (midnight Pacific) and goes on.
The key is read from ~/.study_key. Only the standard library is needed. It won't start before predictions.json is filled in.
"""
import argparse, json, os, random, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.abspath(__file__))
PART3 = os.path.join(ROOT, "..", "part3")
sys.path.insert(1, PART3)
from columns import prompt
from patterns import SYSTEM

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--rpm", type=float, default=8, help="most requests per minute")
ap.add_argument("--workers", type=int, default=1, help="questions asked at the same time")
ap.add_argument("--fake", action="store_true", help="no model, checks the script")
A = ap.parse_args()
URL = os.environ.get("STUDY_URL", "https://generativelanguage.googleapis.com/v1beta") + f"/models/{A.model}:generateContent"
KEY = "" if A.fake else open(os.path.expanduser("~/.study_key")).read().strip()


problems = {}


class DailyLimit(Exception):
    pass


def say(*a):
    print(time.strftime("%H:%M"), *a, flush=True)


def call(user):
    if A.fake:
        return '{"value": "42", "confidence": 90, "data_concern": "no", "note": ""}', 1, 1
    body = {"contents": [{"role": "user", "parts": [{"text": user}]}], "systemInstruction": {"parts": [{"text": SYSTEM}]}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"content-type": "application/json", "x-goog-api-key": KEY})
    with urllib.request.urlopen(req, timeout=90) as r:
        r = json.loads(r.read())
    u = r.get("usageMetadata", {})
    parts = r["candidates"][0].get("content", {}).get("parts", [])
    return "".join(p.get("text", "") for p in parts if not p.get("thought")), u.get("promptTokenCount", 0), u.get("totalTokenCount", 0) - u.get("promptTokenCount", 0)


def ask(user):
    """Text and token counts, or None after 6 failed tries."""
    for attempt in range(6):
        try:
            return call(user)
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")
            if e.code == 429 and "PerDay" in msg:
                raise DailyLimit
            if e.code in (400, 401, 403, 404):
                raise SystemExit(f"stopping: {e.code} {msg[:300]}")
            last = f"{e.code} {msg[:150]}"
        except Exception as e:
            last = repr(e)[:150]
        problems[last[:40]] = problems.get(last[:40], 0) + 1
        time.sleep(min(60, 5 * 2 ** attempt))
    say("skipped one for now:", last)


def wait_for_reset():
    pt = ZoneInfo("America/Los_Angeles")
    now = datetime.now(pt)
    end = (now + timedelta(days=1)).replace(hour=0, minute=3, second=0, microsecond=0)
    say(f"daily limit reached. Waiting until {end.astimezone().strftime('%H:%M')}, leave this window open.")
    while time.time() < end.timestamp():                  # checks the clock, so a sleeping laptop is fine
        time.sleep(min(30, max(1, end.timestamp() - time.time())))
    say("limit reset, going on.")


PRED = json.load(open(os.path.join(ROOT, "predictions.json")))
if not A.fake and any(v is None for v in PRED.values()):
    sys.exit("Fill in predictions.json first.")
Q = [json.loads(l) for l in open(os.path.join(ROOT, "questions.jsonl"))]
main = [(q, v, arm) for q in Q for v in ("clean", "real") for arm in ("types", "ranges")]
random.Random(11).shuffle(main)
rows = [(q, v, "none") for q in Q for v in ("clean", "real")]
random.Random(12).shuffle(rows)
jobs = [(f"{q['qid']}|{v}|{arm}", prompt(q, v, arm)) for q, v, arm in main + rows]
os.makedirs(os.path.join(ROOT, "answers"), exist_ok=True)
path = os.path.join(ROOT, "answers", ("fake" if A.fake else A.model.replace("/", "_")) + ".jsonl")
done = {json.loads(l)["job"] for l in open(path)} if os.path.exists(path) else set()
todo = [j for j in jobs if j[0] not in done]
say(f"{len(done)} saved already, {len(todo)} to ask")
if A.limit:
    todo = todo[:A.limit]

lock, pause = threading.Lock(), threading.Lock()
state = {"n": 0, "next": 0.0, "resets": 0, "stop": None}


def turn():
    """Waits until the next request is allowed, so all workers together stay under --rpm."""
    with lock:
        at = max(time.time(), state["next"])
        state["next"] = at + (0 if A.fake else 60 / A.rpm)
    time.sleep(max(0, at - time.time()))


def work(item):
    job, user = item
    while not state["stop"]:
        seen = state["resets"]
        turn()
        try:
            got = ask(user)
        except DailyLimit:
            with pause:                                   # one worker waits for all of them
                if state["resets"] == seen:
                    if seen >= 5:
                        state["stop"] = "limit reached 6 times, stopping. Run the same command again tomorrow."
                    else:
                        wait_for_reset()
                    state["resets"] += 1
            continue
        except SystemExit as e:
            state["stop"] = str(e)
            return item
        if got is None:
            return item
        with lock:
            f.write(json.dumps({"job": job, "model": A.model, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "text": got[0], "in": got[1], "out": got[2]}, ensure_ascii=False) + "\n")
            f.flush()
            state["n"] += 1
            if state["n"] % 25 == 0:
                say(f"{len(done) + state['n']} of {len(jobs)}", f"retries so far: {problems}" if problems else "")
        return None
    return item


with open(path, "a") as f:
    for round_ in range(3):                               # later rounds retry what was skipped
        with ThreadPoolExecutor(A.workers) as pool:
            todo = [x for x in pool.map(work, todo) if x]
        if not todo or state["stop"]:
            break
if state["stop"]:
    say(state["stop"])
say(f"finished: saved {state['n']}, still missing {len(todo)}, {len(done) + state['n']} of {len(jobs)} in total")
