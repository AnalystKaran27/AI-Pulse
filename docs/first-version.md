# The first version

Before the website, AI Pulse was a small app that ran on your own computer with invented sample
stories. It still works, but the website has replaced it.

## Try it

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
