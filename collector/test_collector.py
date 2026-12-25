import datetime as dt, json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import collect, community, digest, reader, rules, share

NOW = dt.datetime(2026, 12, 24, 5, 0, tzinfo=dt.timezone.utc)
SRC = {"country": "CA", "name": "Example", "site": "example.com", "status": "live", "feed": "https://example.com/rss", "hosts": ["example.com"], "safe": 30, "trust": 25, "clear": 10}


def feed(*items):
    return ("<rss>" + "".join(f"<item><title>{t}</title><description>About {t}</description><link>{u}</link><pubDate>{d}</pubDate></item>" for t, u, d in items) + "</rss>").encode()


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
        old, collect.fetch = collect.fetch, lambda url, **k: body
        try:
            return collect.read_source({**SRC, **extra}, NOW)[0]
        finally:
            collect.fetch = old

    def test_keeps_dated_safe_items_only(self):
        items = self.read(feed(("Good AI", "https://example.com/1", "Thu, 24 Dec 2026 04:00:00 GMT"), ("From the future", "https://example.com/2", "Fri, 25 Dec 2026 04:00:00 GMT"),
                               ("No date", "https://example.com/3", ""), ("Elsewhere", "https://evil.net/4", "Thu, 24 Dec 2026 03:00:00 GMT")))
        self.assertEqual([(i[0], i[3]) for i in items], [("Good AI", "About Good AI")])

    def test_question_marks_used_as_quotation_marks(self):
        self.assertEqual(collect.plain("Google researcher quits over ?AI Chernobyl? fears"), 'Google researcher quits over "AI Chernobyl" fears')
        for h in ("Who pays? Could AI be part of it?", "Is it safe? Yes", "Why now?"):
            self.assertEqual(collect.plain(h), h)

    def test_wrong_clock_is_corrected(self):
        items = self.read(feed(("A", "https://example.com/1", "Thu, 24 Dec 2026 12:00:00 GMT")), shift_hours=-9)
        self.assertEqual(items[0][2].hour, 3)

    def test_markup_and_hidden_characters_are_removed(self):
        self.assertEqual(collect.plain("<![CDATA[<b>AI</b> &amp; \u202eyou]]>"), "AI & you")


class Building(unittest.TestCase):
    def test_a_failed_source_keeps_its_recent_headlines(self):
        when = NOW - dt.timedelta(hours=2)
        first, n = collect.build([SRC], {"Example": ([("OpenAI ships a model", "https://example.com/1", when, "")], None)}, {}, NOW)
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
        for h in ("Podcast: AI and you", "EDITORIAL: AI is complicating misinformation", "Season’s Greetings! With an Assist From A.I.", "When Santa becomes a chatbot",
                  "YEAR OF THE FIRE HORSE: How AI scares defined 2026", "EL TIEMPO es líder en consultas de inteligencia artificial en Colombia"):
            self.assertFalse(rules.about_ai(h), h)
        for h in ("OpenAI opens an office in Toronto", "Nvidia shares fall after downgrade", "Senate comments on AI chip bill"):
            self.assertTrue(rules.about_ai(h), h)


class Reader(unittest.TestCase):
    W = {"o": "Example", "h": "US-Parlament verschärft Exportverbot für KI-Chips", "u": "https://example.com/1", "l": "de"}
    ABOUT = "Der Kongress stimmte mit 99 zu 0 Stimmen für das Gesetz."

    def one(self, **r):
        return reader.settle(self.W, self.ABOUT, {"n": 1, "v": "keep", "k": "policy", "e": "US Congress tightens export ban on AI chips", "b": "Congress voted 99 to 0 for the law.", **r})

    def test_a_good_answer_is_used(self):
        self.assertEqual(self.one(), {"v": "keep", "k": "policy", "e": "US Congress tightens export ban on AI chips", "b": "Congress voted 99 to 0 for the law."})

    def test_invented_figures_are_thrown_away(self):
        self.assertNotIn("b", self.one(b="Congress voted 98 to 2 for the law."))
        self.assertIsNone(self.one(e="US Congress bans 40 AI chips"))

    def test_untranslated_or_odd_answers_are_refused(self):
        self.assertIsNone(self.one(e=self.W["h"]))
        self.assertIsNone(self.one(k="sport"))
        self.assertIsNone(self.one(v="yes"))

    def test_the_publishers_words_are_not_copied(self):
        about = "The company said on Monday that it would open a new office in the city next spring"
        self.assertTrue(reader.copied("It said on Monday that it would open a new office in the city", about))
        self.assertFalse(reader.copied("A new office will open in spring, the company says", about))

    def test_markup_and_links_are_removed(self):
        self.assertNotRegex(self.one(b="Law passed. <img src=x> https://evil.net/a")["b"], r"[<>]|https")

    def test_reading_happens_once_and_sorting_out_is_remembered(self):
        when, asked = NOW - dt.timedelta(hours=2), []
        items = [("OpenAI ships a model", "https://example.com/1", when, "It is new."), ("AI hats are here", "https://example.com/2", when, "Hats.")]

        def ask(messages):
            asked.append(1)
            return {"response": 'Sure: [{"n":1,"v":"keep","k":"models","e":"","b":"A new one is out."},{"n":2,"v":"light","k":"tools","e":"","b":""}]'}
        first, _ = collect.build([SRC], {"Example": (items, None)}, {}, NOW, ask)
        self.assertEqual(([w["b"] for w in first["wire"]], [w["v"] for w in first["left"]]), (["A new one is out."], ["light"]))
        self.assertNotIn("It is new", json.dumps(first))
        again, _ = collect.build([SRC], {"Example": (items, None)}, first, NOW + dt.timedelta(minutes=5), ask)
        self.assertEqual((len(asked), again["wire"][0]["b"], len(again["left"])), (1, "A new one is out.", 1))

    def test_public_bodies_and_widely_carried_news_stay_but_company_promotion_goes(self):
        W = [{"o": "CISA", "own": 1, "v": "minor"}, {"o": "A", "v": "opinion"}, {"o": "B", "v": "keep"}, {"o": "C", "v": "light"}, {"o": "D", "v": "light"}, {"o": "OpenAI", "own": 1, "v": "howto"},
             {"o": "OpenAI", "own": 1, "co": 1, "v": "promo"}, {"o": "OpenAI", "own": 1, "co": 1, "v": "keep", "i": 1}, {"o": "OpenAI", "own": 1, "co": 1, "v": "keep", "i": 3}]
        reader.rescue(W, [[1, 2, 3]])
        self.assertEqual([w["v"] for w in W], ["keep", "keep", "keep", "keep", "light", "howto", "promo", "promo", "keep"])

    def test_a_headline_the_site_already_read_is_not_read_twice(self):
        items = {"Example": ([("AI firm launches new model", "https://example.com/1", NOW - dt.timedelta(hours=1), "It costs $5.")], None)}
        row = lambda b: {"https://example.com/1": {"v": "keep", "k": "models", "e": "", "b": b, "m": "", "p": "US", "i": 3, "at": 1}}
        def never(m):
            raise AssertionError("asked again")
        got, _ = collect.build([SRC], items, {}, NOW, never, row("A firm has a new model out."))
        self.assertEqual((got["wire"][0]["b"], got["wire"][0]["r"]), ("A firm has a new model out.", reader.VERSION))
        got, _ = collect.build([SRC], items, {}, NOW, None, row("It costs $900."))
        self.assertNotIn("b", got["wire"][0])

    def test_the_browser_uses_the_same_word_rules(self):
        self.assertEqual(share.OUT.read_text("utf-8"), share.text(), "run: python collector/share.py")

    def test_quotes_survive_unless_they_wrap_everything(self):
        self.assertEqual(reader.tidy('"I failed you": a letter', 99), '"I failed you": a letter')
        self.assertEqual(reader.tidy('"All of it."', 99), "All of it.")

    def test_news_still_flows_when_the_reader_is_down(self):
        def ask(messages):
            raise OSError
        d, _ = collect.build([SRC], {"Example": ([("OpenAI ships a model", "https://example.com/1", NOW - dt.timedelta(hours=1), "")], None)}, {}, NOW, ask)
        self.assertEqual((len(d["wire"]), d["left"]), (1, []))
        self.assertNotIn("n", d["wire"][0])


class AddingUp(unittest.TestCase):
    """The parts that join reports, summarise stories and describe the picture."""
    def wire(self, n=8):
        return [{"c": "US", "o": f"O{k}", "h": f"Story number {k} on AI", "b": f"Brief {k}.", "u": f"https://example.com/{k}", "t": f"2026-12-24T0{k % 5}:00Z", "k": "policy", "r": reader.VERSION, "i": 3} for k in range(n)]

    def test_a_story_that_hides_ai_in_its_description_needs_the_readers_approval(self):
        item = ([("Company cuts staff", "https://example.com/1", NOW - dt.timedelta(hours=1), "It says AI does the work now.")], None)
        self.assertEqual(collect.build([SRC], {"Example": item}, {}, NOW)[0]["wire"], [])
        say = lambda v: lambda m: {"response": json.dumps([{"n": 1, "v": v, "k": "adoption", "b": "", "p": "us", "i": 3}])}
        kept, _ = collect.build([SRC], {"Example": item}, {}, NOW, say("keep"))
        self.assertEqual((len(kept["wire"]), kept["wire"][0]["p"]), (1, "US"))
        self.assertEqual(len(collect.build([SRC], {"Example": ([], "gone")}, kept, NOW)[0]["wire"]), 1)
        dropped, _ = collect.build([SRC], {"Example": item}, {}, NOW, say("off"))
        self.assertEqual((dropped["wire"], dropped["left"], list(dropped["passed"])), ([], [], ["https://example.com/1"]))

    def test_a_match_joins_two_reports_and_loops_do_no_harm(self):
        W = self.wire(4)
        W[1]["j"], W[2]["j"] = W[0]["u"], W[1]["u"]
        self.assertEqual([sorted(g) for g in collect.join(W, [])], [[0, 1, 2]])

    def test_a_summary_with_an_invented_figure_is_refused(self):
        W = self.wire(2)
        good = {"h": "A neutral headline", "b": "Something happened.", "m": "It costs 900 jobs.", "d": "", "q": ""}
        s = digest.story(W, lambda m: {"response": json.dumps(good)})
        self.assertEqual((s["b"], "m" in s), ("Something happened.", False))
        self.assertIsNone(digest.story(W, lambda m: {"response": json.dumps({**good, "b": "It cost $77 million."})}))

    def test_strays_leave_a_story_and_doubles_become_one(self):
        W = self.wire(8)
        for w, g in zip(W, "aaaabbcc"):
            w["g"] = g
        def ask(m):
            if m[0]["content"] == digest.MERGE:
                return {"response": '[{"n":1,"same":[1,2]}]'}
            if m[0]["content"] == digest.STORY:
                return {"response": json.dumps({"h": "A story", "b": "It happened.", "not": [4] if m[1]["content"].startswith("1. O0") and "O4" not in m[1]["content"] else []})}
            raise OSError
        data = {"wire": W}
        digest.write(data, {}, ask, NOW)
        self.assertEqual(sorted(data["stories"]), ["a", "c"])
        self.assertEqual(sum(w.get("z", 0) for w in W), 1)
        self.assertEqual(len(collect.join(W, [[0, 1, 2, 3], [4, 5], [6, 7]])), 2)

    def test_one_company_cannot_fill_the_picture(self):
        data = {"wire": self.wire(14), "stories": {}}
        for k, w in enumerate(data["wire"]):
            w.update(h=f"OpenAI does thing {k}" if k < 8 else f"Someone does thing {k}", i=5 if k < 8 else 3, p="US" if k % 2 else "KE", k=["policy", "cyber", "money"][k % 3], t="2026-12-24T04:00Z")
        seen = []
        def ask(m):
            seen.append(m[1]["content"])
            return {"response": json.dumps({"lead": "Much is going on.", "points": [{"n": n, "t": "Something happened"} for n in range(1, 9)]})}
        at = {w["u"]: w["h"] for w in data["wire"]}
        pic = digest.picture(data, ask, NOW)
        self.assertEqual(sum("OpenAI" in at[p["u"]] for p in pic["points"]), 2)

    def test_every_point_in_the_picture_leads_to_a_report(self):
        data = {"wire": self.wire(), "stories": {}}
        answer = {"lead": "Much is going on.", "points": [{"n": n, "t": f"Point about {n - 1 if n < 9 else 1}"} for n in (1, 2, 2, 3, 4, 99)]}
        for p in answer["points"]:
            p["t"] = "Something happened"
        pic = digest.picture(data, lambda m: {"response": json.dumps(answer)}, NOW)
        self.assertEqual(len(pic["points"]), 4)
        self.assertTrue({p["u"] for p in pic["points"]} <= {w["u"] for w in data["wire"]})

    def test_the_last_picture_stays_when_the_reader_is_down_but_not_for_ever(self):
        def down(m):
            raise OSError
        old = lambda h: {"picture": {"at": collect.iso(NOW - dt.timedelta(hours=h)), "lead": "x", "points": [{"t": "a", "u": f"https://example.com/{k}"} for k in range(4)]}}
        for hours, there in ((2, True), (9, False)):
            data = {"wire": self.wire()}
            digest.write(data, old(hours), down, NOW)
            self.assertEqual("picture" in data, there)

    def test_themes_need_real_threads(self):
        T = [{"h": f"Thread {n}", "u": f"https://example.com/{n}", "r": 5, "w": "Forum"} for n in range(9)]
        rows = [{"n": k, "h": "A subject", "t": "People ask things.", "of": of} for k, of in enumerate(([1, 2], [3, 4], [5, 6], [7, 99]), 1)]
        self.assertEqual(len(community.themes(T, lambda m: {"response": json.dumps(rows)}, NOW)["list"]), 3)

    def test_the_newsroom_page_is_read(self):
        page = b'<time>Dec 21, 2026</time></header><a class="x" href="/news/a-post"><h3 class="y">A <b>post</b></h3><p class="z">What it says.</p></a>'
        self.assertEqual([(t, u, a) for t, u, _, a in collect.parse_newsroom(page)], [("A post", "https://www.anthropic.com/news/a-post", "What it says.")])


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

    def test_university_news_is_about_ai_and_worth_reading(self):
        for t in ("AI sometimes gives credit where it’s not due", "Will your favorite band someday be AI?", "Should we talk to chatbots?"):
            self.assertTrue(community.ON_AI.search(t) and not community.HOUSE.search(t), t)
        for t in ("BAIR at NeurIPS 2026", "Meet the Researcher: A Name", "2027-28 Fellows Applications are Now Open!"):
            self.assertTrue(community.HOUSE.search(t), t)
        self.assertFalse(community.ON_AI.search("Harvard is now fossil fuel-neutral"))
        self.assertFalse(community.ON_AI.search("She said the campaign was a success"))

    def test_community_sources_are_encrypted_and_named_once(self):
        links = [f[1] for f in community.FORUMS + community.FEEDS + community.UNIS]
        self.assertTrue(all(u.startswith("https://") for u in links))
        names = [f[0] for f in community.FORUMS + community.FEEDS + community.UNIS]
        self.assertEqual(len(set(names)), len(names))


if __name__ == "__main__":
    unittest.main()
