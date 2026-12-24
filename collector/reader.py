"""Reads each new headline once: is it worth showing, which topic is it, what does it say in English, and what is it about?

A free AI model does the reading, working only from the headline and the short description the publisher
puts in its own feed. The description is used here and then thrown away. If the model is unavailable, the
plain word rules in rules.py stand in and the headline appears without a brief.
"""
import concurrent.futures, json, re, urllib.error, urllib.request
from pathlib import Path

MODEL = "@cf/google/gemma-4-26b-a4b-it"   # chosen by comparing three free models on 64 real headlines
BATCH, CALLS, WORKERS = 7, 26, 4   # headlines per question, questions per run, questions at once
TRIES = 4                          # after this many failed attempts a headline is left as it is
VERSION = 2                        # raise this to have every headline read again
WHY = {"off": "Not really about AI", "promo": "Promotion", "opinion": "Opinion, nothing new reported", "light": "Light or seasonal", "roundup": "Round-up or look back", "howto": "Tips or how-to", "minor": "Too minor"}
TOPICS = ("cyber", "policy", "models", "compute", "research", "tools", "adoption", "money")
LANG = {"de": "German", "es": "Spanish", "pt": "Portuguese", "sv": "Swedish"}

PROMPT = (Path(__file__).parent / "prompt.txt").read_text("utf-8")   # shared with the site, which reads late headlines itself


def question(items):
    rows = []
    for n, (w, blurb) in enumerate(items, 1):
        rows.append(f"{n}. Headline: {w['h']}\n   Outlet: {w['o']}{', in ' + LANG.get(w['l'], w['l']) if w.get('l') else ''}\n   Description: {blurb[:700] or '(none)'}")
    return [{"role": "system", "content": PROMPT}, {"role": "user", "content": "\n".join(rows)}]


def text_of(answer):
    """The model's words, whichever of the two usual shapes the service wraps them in."""
    a = answer.get("result", answer)
    if a.get("choices"):
        return a["choices"][0]["message"].get("content") or ""
    r = a.get("response", "")
    return r if isinstance(r, str) else json.dumps(r)


def rows_of(text):
    m = re.search(r"\[\s*\{.*\}\s*\]", text, re.S)
    try:
        got = json.loads(m[0]) if m else []
    except ValueError:
        got = []
    return {r["n"]: r for r in got if isinstance(r, dict) and isinstance(r.get("n"), int)}


_WORDS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
_numbers = lambda s: {re.sub(r"[.,\s]", "", x) for x in re.findall(r"\d[\d.,]*\d|\d", s)}


def tidy(s, limit):
    s = " ".join(re.sub(r"https?://\S+|[<>*_`#]", "", str(s or "")).split())
    if s[:1] in '"“' and s[-1:] in '"”' and not re.search(r'["“”]', s[1:-1]):
        s = s[1:-1]
    return s if 0 < len(s) <= limit else ""


def sound(new, source):
    """A figure that the publisher never gave means the model made something up, so the text is not used."""
    have = _numbers(source) | {_WORDS[w] for w in re.findall(r"[a-z]+", source.lower()) if w in _WORDS}
    return all(n in have for n in _numbers(new))


def same(e, h):
    """True when the "translation" is still the original."""
    a, b = (set(re.findall(r"[^\W\d]{3,}", x.lower())) for x in (e, h))
    return len(a) > 2 and len(a & b) >= len(a) * 0.7


# Sentences that sound like a reason but say nothing.
HOLLOW = re.compile(r"\b(?:highlights?|underscores?|underlines|showcases?|demonstrates the|signals? the (?:growing|increasing)|game.chang|revolutioni|rais(?:es|ing) (?:new |important |further )?questions|demonstrates?|critical for|crucial|revolutioni[sz]e|growing challenges|typically|increasingly (?:being )?integrated|represents a|marks a (?:shift|significant)|potential (?:of|for) AI)\b", re.I)


def copied(new, source, run=11):
    a, b = re.findall(r"\w+", new.lower()), " " + " ".join(re.findall(r"\w+", source.lower())) + " "
    return any(" " + " ".join(a[i:i + run]) + " " in b for i in range(len(a) - run + 1))


def settle(w, blurb, r):
    """Checks one answer. Returns what can be trusted, or None to ask again next time."""
    if r.get("v") != "keep" and r.get("v") not in WHY or r.get("k") not in TOPICS:
        return None
    source, out = w["h"] + " " + blurb, {"v": r["v"], "k": r["k"]}
    e, b = tidy(r.get("e"), 260), tidy(r.get("b"), 420)
    if w.get("l"):
        if not e or not sound(e, source) or same(e, w["h"]):
            return None
        out["e"] = e
    if b and blurb and sound(b, source) and not copied(b, blurb):
        out["b"] = b
    m, p, i = tidy(r.get("m"), 260), str(r.get("p") or "").upper(), r.get("i")
    if m and out["v"] == "keep" and sound(m, source) and not HOLLOW.search(m):
        out["m"] = m
    if re.fullmatch(r"[A-Z]{2}", p):
        out["p"] = "GB" if p == "UK" else p
    if i in (1, 2, 3, 4, 5):
        out["i"] = i
    return out


def read(todo, ask):
    """todo: [(headline record, description)]. Returns ({link: answer}, problems). `ask` sends messages and returns the reply."""
    done = {}

    def one(batch):
        try:
            rows = rows_of(text_of(ask(question(batch))))
        except Exception as e:
            return type(e).__name__ + (f" {e.code} {e.msg}" if hasattr(e, "code") else "")
        for n, (w, blurb) in enumerate(batch, 1):
            r = settle(w, blurb, rows[n]) if n in rows else None
            if r:
                done[w["u"]] = r
        return None if rows else "unreadable answer"

    with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
        problems = [p for p in pool.map(one, [todo[i:i + BATCH] for i in range(0, len(todo), BATCH)][:CALLS]) if p]
        left = [x for x in todo[:BATCH * CALLS] if x[0]["u"] not in done]
        if left and len(problems) < 3:  # a second look, a few at a time; not when the service itself is refusing
            problems += [p for p in pool.map(one, [left[i:i + 3] for i in range(0, len(left), 3)][:6]) if p]
    return done, problems


def asker(url, key):
    def ask(messages):
        body = {"model": MODEL, "messages": messages, "extra": {"chat_template_kwargs": {"enable_thinking": False}}}
        head = {"Authorization": "Bearer " + key, "User-Agent": "Groundswell/1.0", "Content-Type": "application/json"}
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode(), headers=head), timeout=75) as r:
                return json.loads(r.read(2_000_000))
        except urllib.error.HTTPError as e:  # say plainly when it is only the free allowance; never log the raw reply
            why = e.read(500).decode("utf-8", "replace").lower()
            e.msg = "free daily allowance used up" if "neurons" in why or "daily free" in why else "too busy" if "capacity" in why else "refused"
            raise
    return ask


KEPT = ("v", "k", "e", "b", "m", "p", "i", "r", "n", "j", "q", "z")


def rescue(wire, groups):
    """Two things outrank the model: a public body's or tester's own announcement, and a story that three outlets
    chose to carry. A company writing about itself gets no such favour: its post must be news like anyone else's."""
    shared = {k for g in groups if len({wire[k]["o"] for k in g}) > 1 for k in g}
    for k, w in enumerate(wire):
        if w.get("co"):
            if w.get("v") == "keep" and w.get("i") == 1 and k not in shared and not w.get("j"):
                w["v"] = "promo"
        elif w.get("own") and w.get("v") in ("promo", "minor", "opinion"):
            w["v"] = "keep"
    for g in groups:
        if len({wire[k]["o"] for k in g}) >= 3:
            for k in g:
                if wire[k].get("v") in WHY:
                    wire[k]["v"] = "keep"


def sort_out(wire, blurbs, previous, ask, group, ready=None):
    """Adds what earlier editions already learned, reads what is new, and splits the list into shown and left out."""
    known = {w.get("u"): {k: w[k] for k in KEPT if k in w} for w in previous.get("wire", []) + previous.get("left", []) if w.get("r") == VERSION or w.get("n")}
    todo = []
    for w in wire:
        old = known.get(w["u"], {})
        if old.get("r") == VERSION and old.get("k") in TOPICS and (old.get("v") == "keep" or old.get("v") in WHY):
            w.update(old)
        elif old.get("n", 0) < TRIES:
            w["n"] = old.get("n", 0)
            todo.append((w, blurbs.get(w["u"], "")))
        else:
            w["n"] = old["n"]
    for w, blurb in todo:  # headlines the site already had read for somebody who looked in: check the answer and use it
        r = (ready or {}).get(w["u"])
        r = settle(w, blurb, r) if isinstance(r, dict) else None
        if r:
            w.pop("n", None)
            w.update(r, r=VERSION)
    todo = [x for x in todo if "r" not in x[0]]
    note = ""
    if ask and todo:
        done, problems = read(todo, ask)
        for w, _ in todo[:BATCH * CALLS]:
            if w["u"] in done:
                w.pop("n", None)
                w.update(done[w["u"]], r=VERSION)
            elif not problems:  # do not count it against a headline when the service was down
                w["n"] += 1
        note = f"{len(done)} of {len(todo)} new headlines read" + (f", problems: {sorted(set(problems))}" if problems else "")
    for w in wire:
        if not w.get("n"):
            w.pop("n", None)
    rescue(wire, group(wire))
    return [w for w in wire if w.get("v") not in WHY], [w for w in wire if w.get("v") in WHY], note
