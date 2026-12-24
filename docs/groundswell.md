# How Groundswell works

```text
publishers' feeds ─┐
forums, model pages ┼→ collector/collect.py → Cloudflare (locked) → browser
last edition ───────┘        (about every 5 minutes)

Bluesky, Hugging Face, Hacker News ────────────────────────────────→ browser (seconds to a minute)
```

- **Collector.** Reads every feed at once, checks each link, sorts headlines into topics with word
  rules (`rules.py`), groups headlines that tell the same story, and grades each source. Starting
  from the last edition means a source that fails for a while keeps its recent headlines. If under
  half the sources answer, nothing is published and the last good edition stays.
- **Community.** `community.py` visits forums at most every 14 minutes and keeps only titles, links
  and counts. Crude titles and unfiltered models are left out.
- **Browser.** `app.js` looks for a new edition every minute. `live.js` counts Bluesky posts without
  keeping them, only while the chart is on screen.
- **Front door.** `hosting/worker.js` checks the password before serving any file, and stays shut if
  none is set. `hosting/test.sh` tries to get past it. The collector delivers news with a separate key
  worked out from the password, which opens nothing else.
- **Locked down.** The page's security policy lets it run only its own code. TradingView's price
  panel sits in a separate frame that cannot touch the page.

## Written by hand

`site/stories.js` holds the explained stories, storylines and comparisons, written December 24, 2026.
New headlines appear by themselves, but explanations do not: no AI writes them. Each is dated, and a
new headline joins an explained story only within a week of it.

## Known limits

- Topic rules agree with hand labels about 9 times in 10 on the headlines they were tuned on, so
  expect somewhat less on new ones.
- Times are the publishers' own. Feeds often carry a story several minutes after its stated time.
- Headlines in other languages are shown as written, with a Translate link.
