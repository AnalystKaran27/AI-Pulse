# AI Pulse

**Catch up on AI in about five minutes a day.** Open the app, press one button, and get five
stories worth knowing about, in plain English. It's free and runs on your own computer.

![AI Pulse showing a daily brief beside the Catch me up button](docs/brief.png)

> **Early version.** For now AI Pulse shows **invented sample stories**, so you can try how it
> feels. Real news sources come next.

## Get started

1. On this page, click the green **Code** button, then **Download ZIP**.
2. Unzip it. On Windows, right-click the ZIP and choose **Extract All**.
3. Open the **launchers** folder and double-click:
   - **start.command** on a Mac
   - **start.bat** on Windows

AI Pulse opens in your web browser. Keep the small text window open while you use it, and close
that window when you're done.

The first start needs an internet connection and about 200 MB of space, and can take a few
minutes. Later starts are quick.

### If your computer shows a warning

AI Pulse is new and isn't registered with Apple or Microsoft, so you may be asked to confirm the
first time.

- **Mac:** close the message, open **System Settings → Privacy & Security**, scroll down and click
  **Open Anyway**.
- **Windows:** click **More info**, then **Run anyway**.

### Removing it

Delete the AI Pulse folder. Everything it downloaded or saved is inside.

## Your privacy

AI Pulse has no account and no tracking. What it saves stays in the `data` folder on your
computer.

## For developers

Python 3.12, FastAPI and SQLite behind a React, TypeScript and Tailwind interface. You need
[uv](https://docs.astral.sh/uv/) and Node.js 22 or newer.

```bash
cd backend && uv run python -m app
```

For live reload while editing the interface, keep that running and start Vite in a second terminal:

```bash
cd frontend && npm install && npm run dev
```

Run the tests:

```bash
cd backend && uv run pytest
```

`frontend/dist` is committed so that people can run the app without Node.js. After changing the
interface, run `npm run build` in `frontend` and commit the result. CI checks that it matches.

See [docs/architecture.md](docs/architecture.md) for how the pieces fit together.

## Licence

[MIT](LICENSE). Included packages are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
