export type SourceStatus = "idle" | "checking" | "ok" | "failed";
export type Theme = "dark" | "light";

export interface Source {
  id: string;
  name: string;
  status: SourceStatus;
}

export interface Story {
  id: number;
  headline: string;
  why_it_matters: string;
  summary: string;
  category: string;
  label: "confirmed" | "reported" | "rumour";
  companies: string[];
  countries: string[];
  work_relevant: boolean;
  mood: "good" | "mixed" | "bad" | null;
  mood_reason: string | null;
  sources: { source: string; title: string; url: string }[];
}

export interface Home {
  sample: boolean;
  theme: Theme;
  last_run: { finished_at: string; new_stories: number; worth_reading: number } | null;
  active_run_id: number | null;
  sources: Source[];
  brief: Story[];
}

export type RunEvent =
  | { type: "source"; id: string; status: SourceStatus }
  | { type: "done"; new_stories: number; worth_reading: number }
  | { type: "failed" };

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) throw new Error(`${path} answered ${response.status}`);
  return response.json();
}

export const getHome = () => call<Home>("GET", "/api/home");
export const recordVisit = () => call<{ previous: string | null }>("POST", "/api/visits");
export const saveTheme = (theme: Theme) => call("PUT", "/api/settings", { theme });
export const startRun = () => call<{ id: number }>("POST", "/api/runs");
export const resetSample = () => call("POST", "/api/sample/reset");

/** Follow a run. If the connection drops, the browser reconnects and the server replays. */
export function followRun(id: number, onEvent: (event: RunEvent) => void, onLost: () => void) {
  const stream = new EventSource(`/api/runs/${id}/events`);
  let failures = 0;
  stream.onmessage = (message) => {
    failures = 0;
    const event: RunEvent = JSON.parse(message.data);
    if (event.type !== "source") stream.close();
    onEvent(event);
  };
  stream.onerror = () => {
    failures += 1;
    if (stream.readyState === EventSource.CLOSED || failures >= 3) {
      stream.close();
      onLost();
    }
  };
  return () => stream.close();
}
