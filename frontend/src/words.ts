import type { Source } from "./api";

export function summaryLine(newStories: number, worthReading: number): string {
  if (newStories === 0) return "Nothing new since last time. You're all caught up.";
  const day = newStories >= 12 ? "Busy day" : newStories >= 5 ? "Steady day" : "Quiet day";
  const stories = `${newStories} new ${newStories === 1 ? "story" : "stories"}`;
  return `${day}: ${stories}, ${worthReading || "none"} worth your time.`;
}

export function failureLine(sources: Source[]): string | null {
  const names = sources.filter((s) => s.status === "failed").map((s) => s.name);
  if (names.length === 0) return null;
  if (names.length === sources.length)
    return "Couldn't reach any sources. Check your internet connection and try again.";
  const list = new Intl.ListFormat("en", { type: "disjunction" }).format(names);
  return `Couldn't reach ${list} today. Everything else is up to date.`;
}

export function timeAgo(iso: string): string {
  const minutes = Math.round((Date.now() - new Date(iso).getTime()) / 60_000);
  if (minutes < 1) return "just now";
  const format = new Intl.RelativeTimeFormat("en", { numeric: "auto" });
  if (minutes < 60) return format.format(-minutes, "minute");
  if (minutes < 60 * 24) return format.format(-Math.round(minutes / 60), "hour");
  return format.format(-Math.round(minutes / 60 / 24), "day");
}
