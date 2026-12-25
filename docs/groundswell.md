# How Groundswell Daily works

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
- **Reader.** `reader.py` shows each new headline once to an AI model, with the short description from the
  publisher's feed, and asks: keep it or not, which topic, what does it say in English, and what is it
  about? The description is then thrown away. An answer is refused if it contains a figure the publisher
  did not give, copies a long run of the publisher's words, or is not translated. The model cannot drop
  an organisation's own announcement or a story three outlets carry. Raise `VERSION` to have everything
  read again.
- **Stories.** `digest.py` asks the model whether similar headlines report the same event, joins those
  that do, and sums up each shared story: what happened, why it matters, how the outlets differ and
  what is unclear. It sets apart reports that do not belong and merges stories told twice. Every 40
  minutes it writes "The picture", in which each point must lead to a story it came from. A picture older
  than 8 hours is not shown.
- **Hidden stories.** A headline without an AI word in it, but with one in its description, is held back
  until the model confirms that it matters.
- **Community.** `community.py` visits forums at most every 14 minutes and keeps only titles, links
  and counts. The model names the subjects several threads share, always with links to them, and puts
  popular research papers into plain words. University newsrooms and labs are read
  once an hour, and only their headlines about AI are kept. A university that refuses automated visits
  is left out. Crude titles and unfiltered models are left out.
- **Browser.** `app.js` looks for a new edition every minute. `live.js` counts Bluesky posts without
  keeping them, only while the chart is on screen. It also fetches expert posts from Bluesky and related
  Hacker News threads when you open them, and stores neither.
- **Front door.** `hosting/door.js` is the sign-in page, in one file with nothing to load.
  `hosting/worker.js` checks the password before serving any file, and stays shut if
  none is set. `hosting/test.sh` tries to get past it. The collector delivers news with a separate key
  worked out from the password, which opens only the news file and the reader.
- **Locked down.** The page's security policy lets it run only its own code. TradingView's price
  panel sits in a separate frame that cannot touch the page.

## Written by hand

`site/stories.js` holds the explained stories, storylines and comparisons, written December 24, 2026.
New headlines appear by themselves, with short briefs, but these longer explanations do not. Each is dated, and a
new headline joins an explained story only within a week of it.

## Known limits

- Topic rules agree with hand labels about 9 times in 10 on the headlines they were tuned on, so
  expect somewhat less on new ones.
- Anthropic's news page gives a date but no time, so its posts show the day only.
- Times are the publishers' own. Feeds often carry a story several minutes after its stated time.
- Briefs and translations come from a small AI model working from a headline and a sentence or two. They
  can be wrong, and the app says so. Without a description there is no brief.
- What counts as "not worth your time" is a judgement. The Left out page is there to check it.

## Balance

`spread()` (in `site/app.js` and `collector/digest.py`) takes the best stories in order, but only so many about one
company, one topic or one country. It shapes the picture, the top stories, the headline bar and the briefing. The full
list under Every headline is left alone. `rescue()` in `collector/reader.py` protects announcements by governments,
researchers and testers from being filtered out, but not a company's promotion of itself.

## Going back

Opening a panel, the briefing, the search box, or a country or path on the globe adds a step to the browser's history,
so every Back button undoes the last thing that was opened. A page opened from a link gets Home underneath it.

## Catching up without the scheduled job

GitHub starts scheduled jobs when it has room, which can be hours late. So the app does not wait for it:

1. On opening, every five minutes while open, and on Check now, `site/fresh.js` asks the private site for each source
   (`/feed?n=0` and so on). `hosting/feeds.js` reads that one feed from the fixed list and returns only headlines, links,
   times and short descriptions.
2. The browser applies the collector's own word rules. `collector/share.py` writes them to `site/rules.js`, and a test
   fails if the two differ.
3. New headlines appear at once. Then `/brief` has them read with the same instructions (`collector/prompt.txt`). The
   answers are kept, so the collector does not spend the free allowance on them again.

Five outlets refuse requests from Cloudflare (`job_only` in `sources.json`), so only the scheduled job reads those.

What a browser found is stored in that browser until a later edition includes it. Only signed-in visitors can use these
addresses. After each release the job prints how many sources the site can read by itself.

