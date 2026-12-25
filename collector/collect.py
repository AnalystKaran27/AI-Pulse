"""Reads every source once and writes site/data/live.json. Python standard library only.

    python collector/collect.py [--previous https://example.github.io/ai-pulse/data/live.json]

Only a headline, its link, its time, its outlet and our own one or two line brief are ever kept. Never article
text, and never the publisher's description, which is read once by reader.py and thrown away.
Safety rules for links live in `safe_link`; nothing reaches the page without passing it.
"""
import argparse, concurrent.futures, datetime as dt, email.utils, html, json, math, os, re, sys, time, urllib.error, urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

sys.path.insert(0, str(Path(__file__).parent))
import community, digest, reader, rules

ROOT = Path(__file__).parent
OUT = ROOT.parent / "site" / "data" / "live.json"
AGENT = "Mozilla/5.0 (compatible; NewsFeedReader/1.0)"
DAYS = 4
MAX_BYTES = 9_000_000
UTC = dt.timezone.utc


# ---- Fetching ----
class HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            raise urllib.error.URLError("redirected to an unencrypted page")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = urllib.request.build_opener(HttpsOnly)


def fetch(url, timeout=15, first_kb=0):
    if not url.startswith("https://"):
        raise ValueError("not encrypted")
    with _opener.open(urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "*/*"}), timeout=timeout) as r:
        if first_kb:  # a very long feed, newest first: the top of it is enough
            return r.read(first_kb * 1000)
        body = r.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError("too large")
        return body


# ---- Reading a feed ----
def parse_time(text):
    text = text.strip()
    for read in (email.utils.parsedate_to_datetime, lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")),
                 lambda s: dt.datetime.strptime(s, "%d %B %Y - %H:%M") - dt.timedelta(hours=1)):
        try:
            d = read(text)
            return (d if d.tzinfo else d.replace(tzinfo=UTC)).astimezone(UTC)
        except (ValueError, TypeError, IndexError, OverflowError):
            pass
    return None


# Control and direction-changing characters can disguise what a headline says.
_HIDDEN = re.compile(r"[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")


def plain(text, limit=300):
    text = re.sub(r"^\s*<!\[CDATA\[(.*?)\]\]>\s*$", r"\1", text, flags=re.S)
    text = html.unescape(html.unescape(re.sub(r"<[^>]+>", "", text)))
    text = " ".join(_HIDDEN.sub(" ", re.sub(r"<[^>]+>", "", text)).split())
    text = re.sub(r"(?<![^\s(])\?([^\W_][^?]{0,80})\?(?![^\s,.;:)])", r'"\1"', text)  # some feeds write their quotation marks as ?
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _tag(block, *names):
    for n in names:
        m = re.search(rf"<{n}(?:\s[^>]*)?>(.*?)</{n}>", block, re.S)
        if m:
            return plain(m[1], 2000)
    return ""


def parse_feed(body):
    """Reads RSS and Atom with plain patterns, so a hostile file has no XML parser to attack."""
    m = re.search(rb"encoding=[\"']([\w-]+)", body[:200])
    try:
        text = body.decode(m[1].decode() if m else "utf-8")
    except (LookupError, UnicodeDecodeError):
        text = body.decode("utf-8", "replace")
    out = []
    for m in re.finditer(r"<(item|entry)[ >].*?</\1>", text, re.S):
        b = m[0]
        link = _tag(b, "link")
        if not link.startswith("http"):
            a = re.search(r"<link[^>]*rel=[\"']alternate[\"'][^>]*href=[\"']([^\"']+)", b) or re.search(r"<link[^>]*href=[\"']([^\"']+)", b)
            link = html.unescape(a[1]) if a else _tag(b, "guid")
        about = plain(re.sub(r"^\s*\]\]>", "", _tag(b, "description", "summary", "media:description")), 900)
        out.append((plain(_tag(b, "title")), link.strip(), parse_time(_tag(b, "pubDate", "published", "updated", "dc:date")), about))
    return out


def parse_newsroom(body):
    """Anthropic has no feed. Its newsroom page lists a date, a link, a title and a summary for each post."""
    out = []
    for m in re.finditer(r"<time[^>]*>([A-Z][a-z]{2} \d{1,2}, \d{4})</time>((?:(?!<time).){0,1500})", body.decode("utf-8", "replace"), re.S):
        a = re.search(r'href="(/(?:news/|research/)?[a-z0-9-]+)"[^>]*>\s*<h\d[^>]*>(.*?)</h\d>(?:\s*<p[^>]*>(.*?)</p>)?', m[2], re.S) or re.search(r'()<span[^>]*>(.*?)</span>()', m[2], re.S)
        if a and not a[1]:  # in the list further down, the link wraps the whole row and comes before the date
            before = re.findall(r'<a [^>]*href="(/(?:news|research)/[a-z0-9-]+)"', body.decode("utf-8", "replace")[max(0, m.start() - 600):m.start()])
            if not before:
                continue
        when = dt.datetime.strptime(m[1], "%b %d, %Y").replace(hour=12, tzinfo=UTC)
        if a:
            out.append((plain(a[2]), "https://www.anthropic.com" + (a[1] or before[-1]), when, plain(a[3] or "", 900)))
    return out


# ---- Link safety ----
_TRACKING = re.compile(r"utm_|at_|wt_mc|cmp|ref|rss|src|maca|source|fbclid|gclid|mc_", re.I)


def clean_link(url):
    m = re.search(r"\*(https://[^ ]+)$", url)  # a click-tracking redirect: go straight to the real address
    if m:
        url = m[1]
    s = urlsplit(url)
    query = urlencode([(k, v) for k, v in parse_qsl(s.query) if not _TRACKING.match(k)])
    return urlunsplit((s.scheme, s.netloc.lower(), s.path, query, ""))


def safe_link(url, hosts):
    """Encrypted, no login details or odd port, no lookalike letters, and on the publisher's own site."""
    try:
        s = urlsplit(url)
        port = s.port
    except ValueError:
        return False
    h = s.hostname or ""
    return (s.scheme == "https" and not s.username and not s.password and port in (None, 443)
            and re.fullmatch(r"[a-z0-9.-]+", h) is not None and "xn--" not in h
            and not re.search(r"[\s\"'<>\\]", url)
            and any(h == x or h.endswith("." + x) for x in hosts))


def read_source(src, now):
    """Returns (items, problem). Items are (title, link, time, description), newest first."""
    problem = "gave an empty feed"
    for attempt in range(3):  # some feeds come back empty once and full a moment later
        if attempt:
            time.sleep(2)
        try:
            raw = (parse_newsroom if src.get("day_only") else parse_feed)(fetch(src["feed"], first_kb=src.get("first_kb", 0)))
        except urllib.error.HTTPError as e:
            return [], f"answered {e.code}"
        except Exception as e:
            problem = "could not be reached" if isinstance(e, (urllib.error.URLError, TimeoutError, OSError)) else "could not be read"
            continue
        out, seen = [], set()
        for title, link, when, about in raw:
            link = clean_link(link)
            if not title or not when or title in seen or not safe_link(link, src["hosts"]):
                continue
            when += dt.timedelta(hours=src.get("shift_hours", 0))
            if when > now:  # a time in the future is never shown
                if not src.get("day_only") or when - now > dt.timedelta(hours=12):
                    continue
                when = now  # posted today, hour not given
            seen.add(title)
            out.append((title, link, when, about))
        if out:
            return sorted(out, key=lambda x: x[2], reverse=True), None
    return [], problem


# ---- Grading ----
def grade(src, newest, ai_count, now):
    if newest is None:
        return None, "", []
    age = (now - newest).total_seconds() / 3600
    own = src.get("first_hand")
    fresh = (20 if age <= 168 else 13) if own else 20 if age <= 6 else 16 if age <= 16 else 10 if age <= 48 else 4
    depth = 15 if own or ai_count >= 8 else 12 if ai_count >= 4 else 8 if ai_count else 3
    parts = [src["safe"], src["trust"], fresh, depth, src["clear"]]
    total = sum(parts)
    return total, "A" if total >= 88 else "B" if total >= 75 else "C", parts


# ---- Same story, different outlets ----
_STOP = set("the a an of to in on for and or as at by with from is are be was were it its his her their this that these those after over into amid says say said new will how why what when who could can may more than up out about not no us ai i you your we our they has have had but just now first one two de la el los las en y a que del para con por un una se su o e da do das dos em no na os as um uma com mais der die das und mit für von im zu den dem ein eine auf ist nach bei".split())


def words(title):
    w = re.findall(r"[a-z0-9À-ÿ]+(?:[.-][a-z0-9À-ÿ]+)*", title.lower().replace("’s", "").replace("'s", "").replace("a.i.", "ai"))
    out = set()
    for x in w:
        if x in _STOP or len(x) < 2:
            continue
        out.add(re.sub(r"(?:ing|ed|es|s)$", "", x) if len(x) > 5 else x)
    return out


def group_stories(items, threshold=0.34, hours=72):
    """Groups headlines that share enough rare words. Conservative on purpose: a missed match is better than a wrong one."""
    W = [words(i.get("e") or i["h"]) for i in items]
    df = Counter(w for s in W for w in s)
    n = len(items) or 1
    idf = {w: math.log(1 + n / c) for w, c in df.items()}
    norm = [math.sqrt(sum(idf[w] ** 2 for w in s)) or 1 for s in W]
    t = [parse_time(i["t"]) for i in items]

    def sim(a, b):
        both = W[a] & W[b]
        return sum(idf[w] ** 2 for w in both) / (norm[a] * norm[b]) if len(both) >= 3 else 0

    groups = []
    for k in sorted(range(len(items)), key=lambda k: t[k]):
        best, score = None, threshold
        for g in groups:
            if (t[k] - t[g[-1]]).total_seconds() > hours * 3600:
                continue
            s = sum(sim(k, j) for j in g) / len(g)
            if s >= score:
                best, score = g, s
        best.append(k) if best else groups.append([k])
    return [g for g in groups if len({items[k]["o"] for k in g}) >= 2]


def join(items, groups):
    """Adds the matches the reader made ("j" names another report of the same event) to the groups found by words."""
    at, head = {w["u"]: k for k, w in enumerate(items)}, list(range(len(items)))

    def root(k):
        while head[k] != k:
            k = head[k]
        return k
    for g in groups:
        g = [k for k in g if not items[k].get("z")]  # "z": the reader found it does not belong
        for k in g[1:]:
            head[root(k)] = root(g[0])
    for k, w in enumerate(items):
        if w.get("j") in at and not w.get("z"):
            head[root(k)] = root(at[w["j"]])
    out = defaultdict(list)
    for k in range(len(items)):
        out[root(k)].append(k)
    return [g for g in out.values() if len({items[k]["o"] for k in g}) >= 2]


def sim_table(items):
    """How alike two headlines are, by the rare words they share. Returns a function of two positions."""
    W = [words((i.get("e") or i["h"])) for i in items]
    df = Counter(w for s in W for w in s)
    idf = {w: math.log(1 + (len(items) or 1) / c) for w, c in df.items()}
    norm = [math.sqrt(sum(idf[w] ** 2 for w in s)) or 1 for s in W]
    return lambda a, b: sum(idf[w] ** 2 for w in W[a] & W[b]) / (norm[a] * norm[b])


# ---- Putting it together ----
def iso(d):
    return d.strftime("%Y-%m-%dT%H:%MZ")


def build(sources, readings, previous, now, ask=None, ready=None):
    cut = now - dt.timedelta(days=DAYS)
    before, soft = defaultdict(list), set()
    passed = {u: t for u, t in (previous.get("passed") or {}).items() if (parse_time(t) or cut) > cut}
    known = {s["name"]: s for s in sources if s["status"] == "live"}
    for w in previous.get("wire", []) + previous.get("left", []):
        s = known.get(w.get("o"))
        d = parse_time(w.get("t", ""))
        # Checked again on the way in, so an old mistake cannot survive a tightened rule.
        if s and d and cut < d <= now and safe_link(w.get("u", ""), s["hosts"]) and (rules.about_ai(w["h"]) or w.get("s")):
            before[w["o"]].append((w["h"], w["u"], d, ""))
            if w.get("s"):
                soft.add((w["h"], w["u"]))
    past = {o["n"]: o for o in previous.get("outlets", [])}
    wire, blurbs, outlets, working = [], {}, [], 0
    for s in sources:
        o = {"c": s["country"], "n": s["name"], "site": s["site"], "st": s["status"], "own": int(bool(s.get("first_hand"))), "note": s.get("note", "")}
        if s["status"] != "live":
            outlets.append(o)
            continue
        items, problem = readings.get(s["name"], ([], "was not read"))
        merged, seen_u, seen_t = [], set(), set()
        for title, link, when, about in items + before[s["name"]]:
            if link in seen_u or title in seen_t:
                continue
            seen_u.add(link), seen_t.add(title)
            merged.append((title, link, when, about))
        ai = [x for x in merged if cut < x[2] and (rules.about_ai(x[0]) or (x[0], x[1]) in soft or ask and x[1] not in passed and (s.get("ai_only") or rules.maybe_ai(x[0], x[3])))]
        newest = items[0][2] if items else parse_time((past.get(s["name"]) or {}).get("new") or "")
        o["score"], o["g"], o["parts"] = grade(s, newest, len(ai), now)
        o["new"] = iso(newest) if newest else ""
        if problem:
            o["down"] = problem
        else:
            working += 1
        outlets.append(o)
        for title, link, when, about in ai:
            blurbs[link] = about
            w = {"c": s["country"], "o": s["name"], "h": title, "u": link, "t": iso(when), "k": rules.topic(title)}
            if not rules.about_ai(title):
                w["s"] = 1
            if s.get("day_only"):
                w["d"] = 1
            if s.get("first_hand"):
                w["own"] = 1
            if s.get("lang"):
                w["l"] = s["lang"]
            wire.append(w)
    wire.sort(key=lambda w: (w["t"], w["o"]), reverse=True)
    firms = {s["name"] for s in sources if s.get("note", "").startswith("Speaks for itself")}
    for w in wire:
        if w["o"] in firms:
            w["co"] = 1  # a company writing about itself
    wire, left, note = reader.sort_out(wire, blurbs, previous, ask, group_stories, ready)
    if note:
        print("Reader:", note)
    # A story found through its description, not its headline, is only shown once the reader has confirmed it.
    for w in left:
        if w.get("s"):
            passed[w["u"]] = w["t"]
    for w in wire:  # and only if it is solid news, or comes from the organisation itself
        if w.get("s") and w.get("r") and w.get("i", 2) < 3 and not w.get("own"):
            passed[w["u"]] = w["t"]
    wire = [w for w in wire if w["u"] not in passed]
    for w in wire:
        if w.get("s") and w.get("n"):  # asked, no usable answer: not worth asking again
            passed[w["u"]] = w["t"]
    left, wire = [w for w in left if not w.get("s")], [w for w in wire if not w.get("s") or w.get("r")]
    if ask:
        print("Matching:", digest.match(wire, ask, group_stories, sim_table))
    groups = []
    for g in join(wire, group_stories(wire)):
        members = sorted((wire[k] for k in g), key=lambda w: w["t"])
        key = format(abs(hash_text(members[0]["u"])), "x")[:8]
        for w in members:
            w["g"] = key
        groups.append(key)
    return {
        "at": iso(now), "wire": wire, "outlets": sorted(outlets, key=lambda o: -(o.get("score") or 0)),
        "left": left, "passed": passed,
    }, working


def hash_text(s):
    h = 2166136261
    for ch in s.encode():
        h = (h ^ ch) * 16777619 & 0xFFFFFFFF
    return h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--previous", help="address or path of the last live.json")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    now = dt.datetime.now(UTC)
    previous = {}
    if a.previous:
        try:
            previous = json.loads(fetch(a.previous + f"?t={int(now.timestamp())}") if a.previous.startswith("https://") else Path(a.previous).read_bytes())
        except Exception as e:
            print("No earlier edition to carry forward:", type(e).__name__)
    sources = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
    live = [s for s in sources if s["status"] == "live"]
    reads = os.environ.get("READER_URL"), os.environ.get("READER_KEY")
    with concurrent.futures.ThreadPoolExecutor(24) as pool:
        ask = reader.asker(*reads) if all(reads) else None
        talk = pool.submit(community.collect, fetch, previous.get("community"), now, ask)
        readings = dict(zip((s["name"] for s in live), pool.map(lambda s: read_source(s, now), live)))
        try:
            ready = json.loads(Path(os.environ["READY"]).read_bytes())
        except (KeyError, OSError, ValueError):
            ready = {}
        data, working = build(sources, readings, previous, now, ask, ready if isinstance(ready, dict) else {})
        data["community"] = talk.result()
    c = data["community"] or {}
    named = {x["w"] for x in c.get("unis", [])}
    print(f"Community: {len(c.get('forums', []))} of {len(community.FORUMS)} forums, {len(c.get('experts', []))} of {len(community.FEEDS)} writers, {len(named)} of {len(community.UNIS)} universities")
    print("Digests:", digest.write(data, previous, ask, now))
    for name, (_, problem) in readings.items():
        if problem:
            print(f"  {name} {problem}")
    print(f"{working} of {len(live)} sources read, {len(data['wire'])} AI headlines shown, {len(data['left'])} left out, {len({w['g'] for w in data['wire'] if 'g' in w})} shared stories")
    if working < len(live) * 0.5 or len(data["wire"]) < 20:
        sys.exit("Too little came back to trust. Keeping the last good edition.")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
