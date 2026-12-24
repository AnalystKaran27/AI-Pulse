import { motion, MotionConfig } from "framer-motion";
import { Moon, Sun } from "lucide-react";
import { useEffect } from "react";
import { PulseRing } from "./PulseRing";
import { StoryCard } from "./StoryCard";
import { useCatchUp } from "./useCatchUp";
import { failureLine, summaryLine, timeAgo } from "./words";

export function App() {
  const { home, lastVisit, running, error, catchUp, startOver, setTheme } = useCatchUp();
  const theme = home?.theme;

  useEffect(() => {
    if (theme) document.documentElement.dataset.theme = theme;
  }, [theme]);

  const brief = home?.brief ?? [];
  const lastRun = home?.last_run;
  const hasBrief = brief.length > 0;
  const sourceNames = Object.fromEntries(home?.sources.map((s) => [s.id, s.name]) ?? []);
  const trouble = !running && !error && home ? failureLine(home.sources) : null;

  let status = "Press the button to see what's new in AI.";
  if (error) status = error;
  else if (running) status = "Checking your sources…";
  else if (lastRun) status = summaryLine(lastRun.new_stories, lastRun.worth_reading);

  return (
    <MotionConfig reducedMotion="user">
      <div className="mx-auto flex min-h-dvh max-w-7xl flex-col px-4 sm:px-8">
        <header className="flex items-center justify-between gap-4 py-5">
          <h1 className="font-display text-2xl font-bold">AI Pulse</h1>
          {theme && (
            <button
              type="button"
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
              className="flex min-h-11 items-center gap-2 rounded-full border border-line px-4 hover:bg-raised"
            >
              {theme === "dark" ? (
                <Sun aria-hidden className="size-5" />
              ) : (
                <Moon aria-hidden className="size-5" />
              )}
              {theme === "dark" ? "Light theme" : "Dark theme"}
            </button>
          )}
        </header>

        {home?.sample && (
          <p className="rounded-2xl border border-dashed border-soft px-4 py-2.5">
            <strong>Sample data.</strong> Every story and company here is invented, so you can try
            the app before real sources are connected.
          </p>
        )}

        <main
          className={
            hasBrief
              ? "grid flex-1 gap-10 py-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:gap-14"
              : "flex flex-1 flex-col justify-center py-8"
          }
        >
          <section aria-label="Catch up" className={hasBrief ? "lg:sticky lg:top-6 lg:self-start" : ""}>
            <PulseRing sources={home?.sources ?? []} running={running} onPress={() => !running && catchUp()} />
            <div aria-live="polite" className="mx-auto mt-6 max-w-md text-center">
              <p className="font-display text-2xl leading-snug font-semibold text-balance">{status}</p>
              {trouble && <p className="mt-2 text-soft">{trouble}</p>}
            </div>
            {!running && lastRun && (
              <p className="mt-2 text-center text-soft">
                Last caught up {timeAgo(lastRun.finished_at)}
              </p>
            )}
            {!running && !lastRun && lastVisit && (
              <p className="mt-2 text-center text-soft">You last opened AI Pulse {timeAgo(lastVisit)}</p>
            )}
          </section>

          {hasBrief && (
            <section aria-labelledby="brief-title">
              <h2 id="brief-title" className="font-display text-3xl font-bold">
                Your daily brief
              </h2>
              <ol className="mt-5 space-y-4">
                {brief.map((story, i) => (
                  <motion.li
                    key={story.id}
                    initial={{ opacity: 0, y: 16 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: i * 0.08, duration: 0.35 }}
                  >
                    <StoryCard story={story} sourceNames={sourceNames} sample={home!.sample} />
                  </motion.li>
                ))}
              </ol>
            </section>
          )}
        </main>

        {home?.sample && hasBrief && !running && (
          <footer className="pb-8 text-center">
            <button
              type="button"
              onClick={startOver}
              className="min-h-11 px-3 text-soft underline underline-offset-4 hover:text-ink"
            >
              Clear the sample stories and start over
            </button>
          </footer>
        )}
      </div>
    </MotionConfig>
  );
}
