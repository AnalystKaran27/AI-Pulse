# Groundswell Daily

**AI news from around the world, live, in plain language.** An engraved globe shows where stories are
breaking. Every headline comes in English, with a short brief and a safe link to a graded source.

![The Groundswell Daily overview, with a globe, headlines and countries](docs/groundswell.png)

## What it does

- **Gives you the picture first**: one sentence on what is going on in AI, the main developments behind
  it, and where on the globe each is happening.
- **Reads 90 sources** in 36 countries about every five minutes: newspapers, broadcasters, AI
  companies, governments and independent testers.
- **Surfaces what's new** since your last visit as a short briefing: the biggest stories one card at a
  time, with the globe flying to each. It plays by itself, or at your own pace.
- **Catches up by itself.** Opening the app reads 85 of the 90 sources straight away and again every five minutes, so it is
  current even when the scheduled job is late. Check now does it on the spot.
- **Dates every post** with the time its publisher gave it, in your own time zone. If a publisher gives
  only a date, the date is all you see.
- **Goes back in time**: drag a window across the last four days, stretch it, or tap a day.
- **Has a world map** that lights up where the news is, zooms to a region and opens any country.
- **Maps the conversation**: every subject is a sun, with the threads and posts about it in orbit.
- **Shows you around** with a short tour on the first visit.
- **Balanced.** The front page limits how much any one company, topic or country can take up, and each story
  shows where its outlets are based.
- **Leaves out the noise**: promotion, opinion, round-ups and trivia. A "Left out" page shows what was
  dropped and why.
- **Translates and briefs** each headline, says why it matters, and files it under the country it is
  about, not only the one it was published in.
- **Tells each story once**: reports of the same event are joined and summed up, with how the outlets
  differ and what is still unclear.
- **Follows the community**: what people are talking about across eight forums, Hacker News and
  independent writers; what eleven universities are publishing, from Harvard and MIT to Cambridge;
  recent posts by AI researchers and reporters; new research in plain words; and the
  open models people are downloading, with a guide to which ones your computer can run.
- **The swell**: a live chart of how much people are talking about each AI company this minute.

It costs nothing to run and does not track anyone. An open AI model (Google's Gemma) sorts, translates
and briefs the headlines within Cloudflare's free daily allowance. On the free plan it stops at that
allowance and never bills. If it stops, the news carries on without briefs.

## Put it online, privately

The site runs on Cloudflare's free plan behind a password. Without the password, it shows nothing.

1. Make a free [Cloudflare](https://dash.cloudflare.com/sign-up) account and open **Workers & Pages**
   once.
2. Under **My Profile → API Tokens → Create Token**, use the **Edit Cloudflare Workers** template.
   Choose your own account, and all zones.
3. In this repository, open **Settings → Secrets and variables → Actions** and add two secrets:
   - `CLOUDFLARE_API_TOKEN`: the token from step 2
   - `SITE_PASSWORD`: a password of your own, at least 12 characters
4. Open **Actions → Update Groundswell → Run workflow**. Then open the site from Cloudflare:
   **Workers & Pages → groundswell → Visit**.

To lock everyone out, change `SITE_PASSWORD` and run the workflow again.

The news then refreshes by itself. GitHub sometimes starts a refresh late, and the site says so when
that happens. If nobody changes this repository for 60 days, GitHub pauses the refresh and emails
you a button to switch it back on.

## How links are kept safe

A link reaches the page only if it is encrypted, sits on that publisher's own website, and has no
disguised letters, hidden login or odd port. Tracking codes are removed. The rules are in
[`collector/collect.py`](collector/collect.py) and are tested before every update.

Only a headline, its link, its time, its outlet and a brief in our own words are kept, never the article
or the publisher's description.

## Change the sources

Each source is one line in [`collector/sources.json`](collector/sources.json). `trust` (out of 25)
is a judgement, and the other parts of a grade are measured. Before adding a source, check that its
terms allow its feed to be used this way.

## For developers

Plain HTML, CSS and JavaScript in `site/`, Python with no extra packages in `collector/`, and the
password lock in `hosting/`.

```bash
python3 collector/collect.py
```

```bash
python3 -m http.server -d site 8000
```

```bash
python3 collector/test_collector.py
```

[How it works](docs/groundswell.md) · [The first version](docs/first-version.md)
