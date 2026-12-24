import datetime as dt, json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import collect, community, rules

NOW = dt.datetime(2026, 12, 24, 5, 0, tzinfo=dt.timezone.utc)
SRC = {"country": "CA", "name": "Example", "site": "example.com", "status": "live", "feed": "https://example.com/rss", "hosts": ["example.com"], "safe": 30, "trust": 25, "clear": 10}


def feed(*items):
    return ("<rss>" + "".join(f"<item><title>{t}</title><link>{u}</link><pubDate>{d}</pubDate></item>" for t, u, d in items) + "</rss>").encode()


class Links(unittest.TestCase):
    def test_only_the_publishers_own_encrypted_pages_pass(self):
        ok = lambda u: collect.safe_link(u, ["example.com"])
        self.assertTrue(ok("https://example.com/a"))
        self.assertTrue(ok("https://www.example.com/a?id=1"))
        for bad in ("http://example.com/a", "javascript:alert(1)", "https://example.com.evil.net/a", "https://notexample.com/a", "https://user:pw@example.com/a",
                    "https://example.com@evil.net/", "https://example.com:8443/a", "https://exаmple.com/a", "https://xn--exmple-4nf.com/a", 'https://example.com/"onclick=', "https://example.com:x/", ""):
            self.assertFalse(ok(bad), bad)

    def test_tracking_is_removed(self):
        self.assertEqual(collect.clean_link("https://example.com/a?utm_source=x&id=7#top"), "https://example.com/a?id=7")
        self.assertEqual(collect.clean_link("https://redir.example.com/x/*https://www1.example.com/story"), "https://www1.example.com/story")

    def test_unencrypted_addresses_are_never_fetched(self):
        with self.assertRaises(ValueError):
            collect.fetch("http://example.com/")
        with self.assertRaises(Exception):
            collect.HttpsOnly().redirect_request(None, None, 302, "", {}, "http://example.com/")


class Feeds(unittest.TestCase):
    def read(self, body, **extra):
        old, collect.fetch = collect.fetch, lambda url: body
        try:
            return collect.read_source({**SRC, **extra}, NOW)[0]
        finally:
            collect.fetch = old

    def test_keeps_dated_safe_items_only(self):
        items = self.read(feed(("Good AI", "https://example.com/1", "Thu, 24 Dec 2026 04:00:00 GMT"), ("From the future", "https://example.com/2", "Fri, 25 Dec 2026 04:00:00 GMT"),
                               ("No date", "https://example.com/3", ""), ("Elsewhere", "https://evil.net/4", "Thu, 24 Dec 2026 03:00:00 GMT")))
        self.assertEqual([i[0] for i in items], ["Good AI"])

    def test_wrong_clock_is_corrected(self):
        items = self.read(feed(("A", "https://example.com/1", "Thu, 24 Dec 2026 12:00:00 GMT")), shift_hours=-9)
        self.assertEqual(items[0][2].hour, 3)

    def test_markup_and_hidden_characters_are_removed(self):
        self.assertEqual(collect.plain("<![CDATA[<b>AI</b> &amp; \u202eyou]]>"), "AI & you")


class Building(unittest.TestCase):
    def test_a_failed_source_keeps_its_recent_headlines(self):
        when = NOW - dt.timedelta(hours=2)
        first, n = collect.build([SRC], {"Example": ([("OpenAI ships a model", "https://example.com/1", when)], None)}, {}, NOW)
        self.assertEqual(n, 1)
        second, n = collect.build([SRC], {"Example": ([], "answered 403")}, first, NOW + dt.timedelta(minutes=5))
        self.assertEqual((n, len(second["wire"])), (0, 1))
        self.assertEqual(second["outlets"][0]["down"], "answered 403")
        third, _ = collect.build([SRC], {"Example": ([], "answered 403")}, second, NOW + dt.timedelta(days=5))
        self.assertEqual(third["wire"], [])

    def test_a_poisoned_earlier_edition_is_checked_again(self):
        bad = {"wire": [{"o": "Example", "h": "AI", "u": "https://evil.net/", "t": "2026-12-24T04:00Z"}]}
        self.assertEqual(collect.build([SRC], {}, bad, NOW)[0]["wire"], [])

    def test_same_story_is_grouped_and_different_ones_are_not(self):
        mk = lambda o, h, m: {"o": o, "h": h, "t": f"2026-12-24T04:{m:02}Z"}
        a = [mk("A", "SK hynix to invest $10 bln in AI, semiconductor fund", 1), mk("B", "SK hynix to commit $10b to AI, chip investment fund", 5),
             mk("C", "Senate backs AI bill in Chile", 7), mk("D", "OpenAI to open office in Toronto", 9)] + [mk("E", f"word{i} other{i} thing{i}", 10) for i in range(60)]
        self.assertEqual([sorted(g) for g in collect.group_stories(a)], [[0, 1]])


class Rules(unittest.TestCase):
    def test_topics(self):
        for h, k in {"Hackers used AI to break into 80 agencies": "cyber", "Senate passes law limiting chip exports to China": "policy", "OpenAI launches GPT-6.3 Astra": "models",
                     "New data centre needs its own power station": "compute", "Students are using AI at school": "adoption", "S&P downgrades Nvidia credit rating": "money"}.items():
            self.assertEqual(rules.topic(h), k, h)

    def test_only_ai_news(self):
        self.assertTrue(rules.about_ai("Anthropic opens an office"))
        self.assertFalse(rules.about_ai("The aid convoy said it was delayed"))
        self.assertFalse(rules.about_ai("Podcast: AI and you"))


class Sources(unittest.TestCase):
    def test_every_live_source_is_encrypted_and_complete(self):
        S = json.loads((Path(__file__).parent / "sources.json").read_text(encoding="utf-8"))
        self.assertEqual(len({s["name"] for s in S}), len(S))
        for s in S:
            if s["status"] == "live":
                self.assertTrue(s["feed"].startswith("https://"), s["name"])
                self.assertTrue(s["hosts"] and s["safe"] and s["trust"] and s["clear"], s["name"])

    def test_unfit_models_are_hidden(self):
        self.assertTrue(community.UNFIT.search("someone/Model-Uncensored-GGUF"))


if __name__ == "__main__":
    unittest.main()
