import { motion } from "framer-motion";
import {
  Boxes,
  Building2,
  GitBranch,
  Globe,
  Landmark,
  type LucideIcon,
  Mail,
  MessagesSquare,
  Rss,
  ShieldAlert,
  X,
} from "lucide-react";
import type { Source } from "./api";

const ICONS: Record<string, LucideIcon> = {
  huggingface: Boxes,
  github: GitBranch,
  hackernews: MessagesSquare,
  blogs: Building2,
  newsletters: Mail,
  policy: Landmark,
  cyber: ShieldAlert,
  worldnews: Globe,
};

const STATUS_WORDS = {
  idle: "not checked yet",
  checking: "checking",
  ok: "up to date",
  failed: "couldn't be reached",
};

const RADIUS = 40; // percent of the ring's width

interface Props {
  sources: Source[];
  running: boolean;
  onPress: () => void;
}

/** The button, with every source on a ring around it. Each lights up as it finishes. */
export function PulseRing({ sources, running, onPress }: Props) {
  const finished = sources.filter((s) => s.status === "ok" || s.status === "failed").length;
  const share = sources.length ? 1 / sources.length : 1;
  const glow = sources.length ? finished / sources.length : 0;

  return (
    <div className="relative mx-auto aspect-square w-[min(92vw,31rem)] lg:w-full lg:max-w-[31rem]">
      {/* The light grows as sources come in. */}
      <motion.div
        aria-hidden
        className="absolute inset-[12%] rounded-full bg-dawn blur-3xl"
        initial={false}
        animate={{ opacity: 0.05 + glow * 0.2 }}
        transition={{ duration: 0.8 }}
      />

      <svg aria-hidden viewBox="0 0 100 100" className="absolute inset-0 -rotate-90">
        {sources.map((source, i) => (
          <circle
            key={source.id}
            cx="50"
            cy="50"
            r={RADIUS}
            pathLength={1}
            fill="none"
            strokeWidth={source.status === "ok" ? 0.7 : 0.35}
            strokeDasharray={`${share} ${1 - share}`}
            strokeDashoffset={-(i - 0.5) * share}
            className="transition-[stroke] duration-500"
            stroke={source.status === "ok" ? "var(--dawn)" : "var(--line)"}
          />
        ))}
      </svg>

      <ul aria-label="Sources">
        {sources.map((source, i) => {
          const angle = (i * share - 0.25) * 2 * Math.PI;
          return (
            <li
              key={source.id}
              className="absolute size-11 -translate-x-1/2 -translate-y-1/2 sm:size-12"
              style={{
                left: `${50 + RADIUS * Math.cos(angle)}%`,
                top: `${50 + RADIUS * Math.sin(angle)}%`,
              }}
            >
              <SourceDot source={source} />
              <span
                aria-hidden
                className="absolute top-full left-1/2 mt-1 hidden -translate-x-1/2 rounded-full bg-ground px-2 py-0.5 text-sm leading-tight whitespace-nowrap text-soft sm:block"
              >
                {source.name}
              </span>
              <span className="sr-only">
                {source.name}: {STATUS_WORDS[source.status]}
              </span>
            </li>
          );
        })}
      </ul>

      <button
        type="button"
        onClick={onPress}
        aria-disabled={running}
        className="absolute inset-[29%] flex flex-col items-center justify-center rounded-full bg-dawn text-on-dawn transition-transform duration-200 hover:scale-[1.03] active:scale-[0.98] aria-disabled:cursor-default aria-disabled:hover:scale-100 motion-reduce:transform-none"
      >
        <span className="font-display text-[clamp(1.125rem,4.9vw,1.5rem)] leading-[1.05] font-bold">
          {running ? "Catching up" : "Catch me up"}
        </span>
        {running && (
          <span className="mt-1 text-base">
            {finished} of {sources.length}
          </span>
        )}
      </button>
    </div>
  );
}

function SourceDot({ source }: { source: Source }) {
  const Icon = ICONS[source.id] ?? Rss;
  const look = {
    idle: "border-line bg-ground text-soft",
    checking: "border-dawn bg-ground text-dawn",
    ok: "border-dawn bg-dawn text-on-dawn",
    failed: "border-dashed border-soft bg-ground text-soft",
  }[source.status];

  return (
    <>
      {source.status === "checking" && (
        <motion.span
          aria-hidden
          className="absolute inset-0 rounded-full border-2 border-dawn"
          animate={{ scale: [1, 1.5], opacity: [0.7, 0] }}
          transition={{ duration: 1.3, repeat: Infinity, ease: "easeOut" }}
        />
      )}
      <span
        className={`relative flex size-full items-center justify-center rounded-full border-2 transition-colors duration-300 ${look}`}
      >
        <Icon aria-hidden className="size-5" />
        {source.status === "failed" && (
          <span className="absolute -top-1 -right-1 rounded-full bg-ink p-0.5 text-ground">
            <X aria-hidden className="size-3" strokeWidth={3} />
          </span>
        )}
      </span>
    </>
  );
}
