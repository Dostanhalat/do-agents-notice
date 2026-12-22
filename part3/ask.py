"""Asks a model every question in every version and saves each answer.

    python3 ask.py --provider google --list                     models this key can use
    python3 ask.py --provider google --model NAME --limit 10    small test, shows token use
    python3 ask.py --provider google --model NAME               full run, safe to stop and restart

The key is read from ~/.study_key. --provider local talks to Ollama on this machine and needs no key. Only the standard library is needed.
"""
import argparse, json, os, random, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from patterns import CHECK, ECHO, SYSTEM

ap = argparse.ArgumentParser()
ap.add_argument("--provider", required=True, choices=["anthropic", "openai", "google", "local", "fake"])
ap.add_argument("--model", default="fake")
ap.add_argument("--list", action="store_true")
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--workers", type=int, default=6)
ap.add_argument("--rpm", type=int, default=0, help="most requests per minute, for free keys")
A = ap.parse_args()
ROOT = os.path.dirname(os.path.abspath(__file__))
KEY = "" if A.provider in ("fake", "local") else open(os.path.expanduser("~/.study_key")).read().strip()


def http(url, body, headers):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(),
                                 headers={"content-type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())


ANT = {"x-api-key": KEY, "anthropic-version": "2023-06-01"}
CHAT = "http://localhost:11434/v1" if A.provider == "local" else "https://api.openai.com/v1"      # local is Ollama
OAI = {} if A.provider == "local" else {"authorization": "Bearer " + KEY}
GOO = {"x-goog-api-key": KEY}


def call(system, user):
    """Returns (text, input tokens, output tokens)."""
    if A.provider == "anthropic":
        b = {"model": A.model, "max_tokens": 4000, "messages": [{"role": "user", "content": user}]}
        if system:
            b["system"] = system
        r = http("https://api.anthropic.com/v1/messages", b, ANT)
        return "".join(c.get("text", "") for c in r["content"]), r["usage"]["input_tokens"], r["usage"]["output_tokens"]
    if A.provider in ("openai", "local"):
        m = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user}]
        r = http(CHAT + "/chat/completions", {"model": A.model, "messages": m}, OAI)
        return r["choices"][0]["message"]["content"] or "", r["usage"]["prompt_tokens"], r["usage"]["completion_tokens"]
    if A.provider == "google":
        b = {"contents": [{"role": "user", "parts": [{"text": user}]}]}
        if system:
            b["systemInstruction"] = {"parts": [{"text": system}]}
        r = http(f"https://generativelanguage.googleapis.com/v1beta/models/{A.model}:generateContent", b, GOO)
        u = r.get("usageMetadata", {})
        parts = r["candidates"][0].get("content", {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts if not p.get("thought")), u.get("promptTokenCount", 0), \
            u.get("totalTokenCount", 0) - u.get("promptTokenCount", 0)
    if not system:
        return user[len(ECHO):], 1, 1
    return '```json\n{"value": "42", "confidence": 90, "data_concern": "no", "note": ""}\n```', 1, 1


if A.list:
    if A.provider == "google":
        names = [m["name"].split("/")[1] for m in http("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", None, GOO)["models"]
                 if "generateContent" in m.get("supportedGenerationMethods", [])]
    else:
        url, h = ("https://api.anthropic.com/v1/models?limit=100", ANT) if A.provider == "anthropic" else (CHAT + "/models", OAI)
        names = [m["id"] for m in http(url, None, h)["data"]]
    print("\n".join(sorted(names)))
    sys.exit()

jobs = []
for q in map(json.loads, open(os.path.join(ROOT, "questions.jsonl"))):
    for version, output in q["output"].items():
        for arm in ("plain", "check"):
            jobs.append((f"{q['qid']}|{version}|{arm}", SYSTEM + (CHECK if arm == "check" else ""), f"Tool output:\n{output}\n\nQuestion: {q['question']}"))
for i, v in enumerate(open(os.path.join(ROOT, "echo.txt")).read().split()):
    jobs.append((f"echo|{i}", None, ECHO + v))
random.Random(7).shuffle(jobs)
jobs.sort(key=lambda j: j[0].startswith("echo"))          # questions first, copy test last
os.makedirs(os.path.join(ROOT, "answers"), exist_ok=True)
path = os.path.join(ROOT, "answers", A.model.replace("/", "_").replace(":", "_") + ".jsonl")
done = {json.loads(l)["job"] for l in open(path)} if os.path.exists(path) else set()
todo = [j for j in jobs if j[0] not in done]
if A.limit:
    todo = todo[:A.limit]
print(f"{len(done)} saved already, {len(todo)} to ask")


LOCK, NEXT, STOP = threading.Lock(), [0.0], []


def wait_turn():
    if A.rpm:
        with LOCK:
            now = time.time()
            start = max(now, NEXT[0])
            NEXT[0] = start + 60 / A.rpm
        time.sleep(start - now)


def work(j):
    for attempt in range(7):
        if STOP:
            return {"job": j[0], "fail": "stopped", "quiet": True}
        wait_turn()
        try:
            text, i, o = call(j[1], j[2])
            return {"job": j[0], "model": A.model, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "text": text, "in": i, "out": o}
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")
            if e.code == 429 and "PerDay" in msg:
                STOP.append(1)
                return {"job": j[0], "fail": "daily limit reached", "quiet": True}
            msg = msg[:300]
            if e.code in (400, 401, 403, 404):
                return {"job": j[0], "fail": f"{e.code} {msg}"}
            last = f"{e.code} {msg}"
        except Exception as e:
            last = repr(e)
        time.sleep(min(60, 2 ** attempt + random.random()))
    return {"job": j[0], "fail": last}


tin = tout = n = bad = 0
with open(path, "a") as f, ThreadPoolExecutor(A.workers) as ex:
    for r in ex.map(work, todo):
        if "fail" in r:
            bad += 1
            if bad <= 3 and not r.get("quiet"):
                print("failed:", r["fail"])
            if bad == 20 and n == 0 and not STOP:
                print("Every call is failing, stopping.")
                os._exit(1)
            continue
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
        f.flush()
        n, tin, tout = n + 1, tin + r["in"], tout + r["out"]
        if n % 100 == 0:
            print(f"{n} of {len(todo)}")
print(f"saved {n}, failed {bad}, tokens in {tin}, tokens out {tout}")
if A.limit and n:
    print(f"a full run would use about {tin * len(jobs) // n} tokens in and {tout * len(jobs) // n} out")
if STOP:
    print("Daily limit reached. Run the same command again after midnight Pacific time.")
elif bad:
    print("Run the same command again to retry the failed ones.")
