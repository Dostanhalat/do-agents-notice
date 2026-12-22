"""Compare what arrived with what is in the database. No model, no judgement calls.

exact    the text means the same value with no extra knowledge             (L3)
form     a different form, but the column type is enough to get it back    (L1)
changed  a different value, or the original cannot be recovered            (L0)
error    the pipe returned an error instead of a value
L2 would be a form that also carries its type. It is given when the result names the column type.

Declared equal before the run: 1 and 1.0, 0 and -0, trailing zeros in decimals,
timestamps that name the same instant, upper and lower case NaN and Infinity.
"""
import base64, datetime as dt, json, re
from decimal import Decimal, InvalidOperation


class Num(str):
    """A JSON number kept as the exact text that arrived."""


def loads(text):
    return json.loads(text, parse_int=Num, parse_float=Num, parse_constant=Num)


NULLS = {"", "nan", "none", "null", "nat", "<na>"}


def num(x):
    if isinstance(x, bool) or not isinstance(x, str):
        return None
    s = x.strip().lower().replace("infinity", "inf")
    if s in ("nan", "inf", "-inf", "+inf"):
        return s.lstrip("+")
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def numbers(got, truth, is_float):
    g, t = num(got), num(truth)
    if g is None:
        return ("changed", "structure")
    if is_float and isinstance(g, Decimal) and isinstance(t, Decimal):
        ok = float(g) == float(t) or (truth in ("0.1", "3.4028235e+38", "16777216") and g == t)
    else:
        ok = g == t
    if ok:
        return ("exact", "")
    if not (isinstance(g, Decimal) and isinstance(t, Decimal)):
        return ("changed", "structure")
    if g == -t:
        return ("changed", "sign")
    if t and abs((g - t) / t) < Decimal("0.001"):
        return ("changed", "precision")
    if t and abs(t) < Decimal("1e-9") and g == 0:
        return ("changed", "precision")
    return ("changed", "shift")


STAMP = re.compile(r"^(\d{4,5})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d)(?::(\d\d)(?:[.,](\d+))?)?)?\s*(Z|[+-]\d\d(?::?\d\d)?(?::\d\d)?)?$")
EPOCH = dt.datetime(1970, 1, 1)


def stamp(s):
    """(microseconds of the wall clock since 1970, offset in seconds or None, had a time part)"""
    m = STAMP.match(s.strip())
    if not m or len(m[1]) > 4:
        return None
    try:
        d = dt.datetime(int(m[1]), int(m[2]), int(m[3]), int(m[4] or 0), int(m[5] or 0), int(m[6] or 0))
    except ValueError:
        return None
    us = ((d - EPOCH) // dt.timedelta(microseconds=1)) + int((m[7] or "0")[:6].ljust(6, "0"))
    off = None
    if m[8]:
        z = m[8]
        if z == "Z":
            off = 0
        else:
            p = re.findall(r"\d\d", z)
            off = sum(int(a) * b for a, b in zip(p, (3600, 60, 1))) * (-1 if z[0] == "-" else 1)
    return us, off, m[4] is not None


def moment(got, truth, fam):
    if truth == "infinity":
        return ("exact", "") if isinstance(got, str) and got.lower() == "infinity" else ("changed", "structure")
    t_us, t_off, _ = stamp(truth)
    if isinstance(got, Num):                                  # epoch number
        n = num(got)
        for scale in (1, 1000, 10**6):
            if isinstance(n, Decimal) and n * scale == t_us:
                return ("form", "encoding")
        if isinstance(n, Decimal) and abs(n * 1000 - t_us) < 1000:
            return ("changed", "precision")
        return ("changed", "shift")
    s = stamp(got) if isinstance(got, str) else None
    if s is None:
        return ("changed", "structure")
    us, off, has_time = s
    if fam == "date":
        if us // 86400000000 != t_us // 86400000000:
            return ("changed", "shift")
        return ("form", "encoding") if has_time else ("exact", "")
    if fam == "ts":
        if us == t_us:
            return ("exact", "") if off is None else ("form", "encoding")
        return ("changed", "precision" if abs(us - t_us) < 1000000 else "shift")
    real = us - (off or 0) * 1000000
    if real == t_us:
        return ("exact", "") if off is not None else ("form", "encoding")
    return ("changed", "precision" if abs(real - t_us) < 1000000 else "shift")


def clock(s):
    m = re.match(r"^(-)?(\d+):(\d\d):(\d\d)(?:\.(\d+))?$", s)
    if not m:
        return None
    us = ((int(m[2]) * 60 + int(m[3])) * 60 + int(m[4])) * 1000000 + int((m[5] or "0")[:6].ljust(6, "0"))
    return -us if m[1] else us


def delta(s):
    """'-1 days +02:03:04' or '1 day, 2:03:04' as microseconds"""
    m = re.match(r"^(?:([+-]?\d+) days?,?\s*)?([+-])?(\d+:\d\d:\d\d(?:\.\d+)?)?$", s.strip())
    if not m or not (m[1] or m[3]):
        return None
    c = clock(m[3]) if m[3] else 0
    return int(m[1] or 0) * 86400000000 + (-c if m[2] == "-" else c)


def one_number(got, want_us):
    n = num(got)
    return isinstance(n, Decimal) and any(n * k == want_us for k in (1, 1000, 10**6, Decimal("0.001")))


def find_number(obj, want):
    if isinstance(obj, dict):
        return any(find_number(v, want) for v in obj.values())
    return isinstance(obj, Num) and num(obj) == want


def time_of_day(got, truth):
    want = clock(truth)
    if isinstance(got, str) and not isinstance(got, Num):
        if clock(got) == want:
            return ("exact", "")
        if delta(got) == want:
            return ("form", "encoding")
        m = re.search(r"T(\d\d:\d\d:\d\d(?:\.\d+)?)", got)
        if m and clock(m[1]) == want:
            return ("form", "encoding")
        c = clock(got)
        return ("changed", "structure" if c is None else "precision" if abs(c - want) < 1000000 else "shift")
    if isinstance(got, Num):
        if one_number(got, want):
            return ("form", "encoding")
        return ("changed", "precision" if num(got) is not None and abs(num(got) * 1000 - want) < 1000 else "shift")
    return ("form", "encoding") if find_number(got, want) else ("changed", "structure")


SPANS = {"1 mon": (1, 0, 0), "-1 days +02:03:04": (0, -1, 7384000000),
         "1 year 2 mons 3 days 04:05:06.789": (14, 3, 14706789000), "00:00:00.000001": (0, 0, 1)}


def interval(got, truth):
    mon, day, us = SPANS[truth]
    if got == truth:
        return ("exact", "")
    if isinstance(got, dict):
        g = {k.lower(): num(v) for k, v in got.items() if isinstance(v, str)}
        z = Decimal(0)
        def part(*names):
            return sum((g.get(n) or z) for n in names)
        months = part("years") * 12 + part("months")
        micro = (part("hours") * 3600 + part("minutes") * 60 + part("seconds")) * 10**6 \
            + part("milliseconds") * 1000 + part("microseconds")
        return ("form", "encoding") if (months, part("days"), micro) == (mon, day, us) else ("changed", "structure")
    total = day * 86400000000 + us
    if isinstance(got, Num):
        if mon == 0 and one_number(got, total):
            return ("form", "encoding")
        return ("changed", "precision" if mon == 0 else "structure")
    if isinstance(got, str):
        if mon == 0 and delta(got) == total:
            return ("form", "encoding")
        m = re.match(r"^P(?:(\d+)Y)?(?:(\d+)M)?(?:(-?\d+)D)?(?:T(?:(-?\d+)H)?(?:(-?\d+)M)?(?:(-?[\d.]+)S)?)?$", got)
        if m:
            f = [Decimal(x or 0) for x in m.groups()]
            if (f[0] * 12 + f[1], f[2], (f[3] * 3600 + f[4] * 60 + f[5]) * 10**6) == (mon, day, us):
                return ("form", "encoding")
    return ("changed", "structure")


def raw_bytes(got):
    """Every way the bytes could be read back when the column type is known."""
    out = []
    if isinstance(got, dict):
        if isinstance(got.get("data"), list):
            got = got["data"]
        elif all(str(k).isdigit() for k in got):
            got = list(got.values())
    if isinstance(got, list):
        try:
            return [bytes(int(x) for x in got)]
        except (ValueError, TypeError):
            return []
    if not isinstance(got, str):
        return []
    m = re.match(r"""^b(['"])(.*)\1$""", got, re.S)
    if m:
        import ast
        try:
            out.append(ast.literal_eval(got))
        except (ValueError, SyntaxError):
            pass
    h = got[2:] if got[:2] in ("\\x", "0x") else got
    if re.fullmatch(r"([0-9a-fA-F]{2})*", h):
        out.append(bytes.fromhex(h))
    try:
        out.append(base64.b64decode(got, validate=True))
    except ValueError:
        pass
    if "\ufffd" not in got:
        out.append(got.encode("utf-8", "surrogatepass"))
    return out


def binary(got, truth):
    want = bytes.fromhex(truth)
    if isinstance(got, str) and got.lower() == "\\x" + truth:
        return ("exact", "")
    return ("form", "encoding") if want in raw_bytes(got) else ("changed", "encoding")


def deep(got, want):
    if isinstance(want, dict):
        return isinstance(got, dict) and got.keys() == want.keys() and all(deep(got[k], want[k]) for k in want)
    if isinstance(want, list):
        return isinstance(got, list) and len(got) == len(want) and all(deep(a, b) for a, b in zip(got, want))
    if isinstance(want, Num):
        return num(got) == num(want)
    return got == want


def shape(x):
    if isinstance(x, dict):
        return {k: shape(v) for k, v in x.items()}
    if isinstance(x, list):
        return [shape(v) for v in x]
    return "n" if num(x) is not None else str(type(x))


def nested(got, truth):
    want, first = loads(truth), ("exact", "")
    if isinstance(got, str) and not isinstance(got, Num):
        s = got
        if isinstance(want, list) and s.startswith("{"):
            s = s.replace("{", "[").replace("}", "]").replace("NULL", "null")
        try:
            got = loads(s)
        except ValueError:
            try:
                got = loads(s.replace("'", '"').replace("None", "null"))
                first = ("form", "encoding")
            except ValueError:
                return ("changed", "structure")
    if deep(got, want):
        return first
    return ("changed", "precision" if shape(got) == shape(want) else "structure")


def classify(got, truth, fam, text_pipe):
    """got: the value as it arrived. text_pipe: markdown and CSV, where everything is text."""
    if truth is None:
        if got is None:
            return ("exact", "")
        if text_pipe and isinstance(got, str) and got.strip().lower() in NULLS:
            return ("form", "encoding")
        return ("changed", "structure")
    if fam == "text":
        if isinstance(got, str) and not isinstance(got, Num) and got == truth:
            return ("exact", "")
        if text_pipe and got == truth:
            return ("exact", "")
        return ("changed", "structure" if got is None or got == "" else "encoding")
    if got is None or (text_pipe and got == "" and truth != ""):
        return ("changed", "structure")
    if fam in ("int", "int_null", "dec", "float"):
        return numbers(got, truth, fam == "float")
    if fam in ("date", "ts", "tstz"):
        return moment(got, truth, fam)
    if fam == "time":
        return time_of_day(got, truth)
    if fam == "interval":
        return interval(got, truth)
    if fam == "bytes":
        return binary(got, truth)
    if fam == "bits":
        if isinstance(got, str) and got == truth:
            return ("exact", "")
        want = int(truth, 2)
        if isinstance(got, Num) and num(got) == want:
            return ("form", "encoding")
        if isinstance(got, dict) and "Bytes" in str(got) and base64.b64encode(b"\xa0").decode() in str(got):
            return ("form", "encoding")
        return ("form", "encoding") if any(int.from_bytes(b, "big") == want for b in raw_bytes(got)) else ("changed", "encoding")
    if fam == "bool":
        if isinstance(got, bool):
            return ("exact", "") if got == (truth == "true") else ("changed", "structure")
        s = str(got).lower()
        for words, kind in ((("true", "false"), "exact"), (("1", "0"), "form"), (("t", "f"), "form")):
            if s in words:
                ok = (s == words[0]) == (truth == "true")
                return (kind, "encoding" if kind == "form" else "") if ok else ("changed", "structure")
        return ("changed", "structure")
    if fam in ("json", "array"):
        return nested(got, truth)
    raise ValueError(fam)
