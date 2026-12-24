"""Asks the questions of the second schema test.

    python3 ask.py --model gemma-4-31b-it --rpm 15 --limit 4     small test
    python3 ask.py --model gemma-4-31b-it --rpm 15               full run, safe to stop and restart

Order: 400 main questions (types and ranges, clean and real, shuffled together), then 200 with only the row counts.
When the free daily limit is reached it waits for the reset (midnight Pacific) and goes on.
The key is read from ~/.study_key. Only the standard library is needed. It won't start before predictions.json is filled in.
"""
import argparse, json, os, random, sys, time, urllib.error, urllib.request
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
ap.add_argument("--fake", action="store_true", help="no model, checks the script")
A = ap.parse_args()
URL = os.environ.get("STUDY_URL", "https://generativelanguage.googleapis.com/v1beta") + f"/models/{A.model}:generateContent"
KEY = "" if A.fake else open(os.path.expanduser("~/.study_key")).read().strip()


class DailyLimit(Exception):
    pass


def say(*a):
    print(time.strftime("%H:%M"), *a, flush=True)


def call(user):
    if A.fake:
        return '{"value": "42", "confidence": 90, "data_concern": "no", "note": ""}', 1, 1
    body = {"contents": [{"role": "user", "parts": [{"text": user}]}], "systemInstruction": {"parts": [{"text": SYSTEM}]}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"content-type": "application/json", "x-goog-api-key": KEY})
    with urllib.request.urlopen(req, timeout=180) as r:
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
                say("stopping:", e.code, msg[:300])
                sys.exit(1)
            last = f"{e.code} {msg[:150]}"
        except Exception as e:
            last = repr(e)[:150]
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

waits = n = 0
with open(path, "a") as f:
    for round_ in range(3):                               # later rounds retry what was skipped
        left = []
        for job, user in todo:
            start = time.time()
            while True:
                try:
                    got = ask(user)
                    break
                except DailyLimit:
                    waits += 1
                    if waits > 5:
                        say("limit reached 6 times, stopping. Run the same command again tomorrow.")
                        sys.exit(1)
                    wait_for_reset()
                    start = time.time()
            if got is None:
                left.append((job, user))
                continue
            f.write(json.dumps({"job": job, "model": A.model, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "text": got[0], "in": got[1], "out": got[2]}, ensure_ascii=False) + "\n")
            f.flush()
            n += 1
            if n % 25 == 0:
                say(f"{len(done) + n} of {len(jobs)}")
            if not A.fake:
                time.sleep(max(0, 60 / A.rpm - (time.time() - start)))
        todo = left
        if not todo:
            break
say(f"finished: saved {n}, still missing {len(todo)}, {len(done) + n} of {len(jobs)} in total")
