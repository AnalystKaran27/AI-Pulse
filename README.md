# Groundswell

**AI news from around the world, live, in plain language.** A dark 3D globe shows where stories are
breaking. Every headline opens at the publisher, and every source is graded.

![The Groundswell overview, with a globe, headlines and countries](docs/groundswell.png)

## What it does

- **Reads 76 sources** in 35 countries about every five minutes: newspapers, broadcasters, AI
  companies, governments and independent testers.
- **Surfaces what's new** since your last visit, played back on the globe in the order it happened.
- **Compares coverage** of the same story from different countries.
- **Follows the community**: busy threads from the OpenAI, Hugging Face, Google and Nvidia forums,
  Hacker News, and the open models people are downloading, with a guide to which ones your computer
  can run.
- **The swell**: a live chart of how much people are talking about each AI company this minute.

It costs nothing to run. There are no accounts, no tracking and no AI model behind it.

## Put it online

1. In this repository, open **Settings → Pages**. Under **Source**, choose **GitHub Actions**.
2. Open **Actions → Publish Groundswell → Run workflow**.

The site then refreshes by itself. GitHub sometimes starts a refresh late, and the site says so when
that happens. If nobody changes this repository for 60 days, GitHub pauses the refresh and emails
you a button to switch it back on.

## How links are kept safe

A link reaches the page only if it is encrypted, sits on that publisher's own website, and has no
disguised letters, hidden login or odd port. Tracking codes are removed. The rules are in
[`collector/collect.py`](collector/collect.py) and are tested before every update.

Only a headline, its link, its time and its outlet are kept, never the article.

## Change the sources

Each source is one line in [`collector/sources.json`](collector/sources.json). `trust` (out of 25)
is a judgement, and the other parts of a grade are measured. Before adding a source, check that its
terms allow its feed to be used this way.

## For developers

Plain HTML, CSS and JavaScript in `site/`, and Python with no extra packages in `collector/`.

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
