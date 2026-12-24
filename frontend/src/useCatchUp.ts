import { useCallback, useEffect, useRef, useState } from "react";
import * as api from "./api";

const NOT_RESPONDING =
  "AI Pulse isn't responding. Check that its window is still open, then try again.";

export function useCatchUp() {
  const [home, setHome] = useState<api.Home | null>(null);
  const [lastVisit, setLastVisit] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const stopFollowing = useRef<() => void>(undefined);

  const fail = useCallback((message: string) => {
    setRunning(false);
    setError(message);
  }, []);

  const load = useCallback(async () => {
    try {
      const next = await api.getHome();
      setHome(next);
      return next;
    } catch {
      fail(NOT_RESPONDING);
    }
  }, [fail]);

  const begin = useCallback(() => {
    setRunning(true);
    setError(null);
    setHome((h) => h && { ...h, sources: h.sources.map((s) => ({ ...s, status: "idle" })) });
  }, []);

  const follow = useCallback(
    (id: number) => {
      begin();
      stopFollowing.current?.();
      stopFollowing.current = api.followRun(
        id,
        async (event) => {
          if (event.type === "source") {
            setHome(
              (h) =>
                h && {
                  ...h,
                  sources: h.sources.map((s) =>
                    s.id === event.id ? { ...s, status: event.status } : s,
                  ),
                },
            );
          } else if (event.type === "done") {
            await load();
            setRunning(false);
          } else {
            fail("Something went wrong while sorting the stories. Please try again.");
          }
        },
        () => fail(NOT_RESPONDING),
      );
    },
    [begin, fail, load],
  );

  useEffect(() => {
    load().then((h) => {
      // The page was reloaded in the middle of a catch-up: pick it up again.
      if (h?.active_run_id) follow(h.active_run_id);
    });
    api.recordVisit().then((v) => setLastVisit(v.previous), () => {});
    return () => stopFollowing.current?.();
  }, [follow, load]);

  const catchUp = async () => {
    begin();
    try {
      if (!home) await load();
      follow((await api.startRun()).id);
    } catch {
      fail(NOT_RESPONDING);
    }
  };

  const startOver = async () => {
    try {
      await api.resetSample();
      await load();
    } catch {
      fail(NOT_RESPONDING);
    }
  };

  const setTheme = (theme: api.Theme) => {
    setHome((h) => h && { ...h, theme });
    api.saveTheme(theme).catch(() => {}); // it still applies until the page is closed
  };

  return { home, lastVisit, running, error, catchUp, startOver, setTheme };
}
