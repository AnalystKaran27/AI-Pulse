import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown, ExternalLink } from "lucide-react";
import { type CSSProperties, useId, useState } from "react";
import type { Story } from "./api";

const LABELS = { confirmed: "Confirmed", reported: "Reported", rumour: "Rumour" };
const MOODS = {
  good: { emoji: "👍", words: "Mostly positive" },
  mixed: { emoji: "😐", words: "Mixed" },
  bad: { emoji: "👎", words: "Mostly negative" },
};

interface Props {
  story: Story;
  sourceNames: Record<string, string>;
  sample: boolean;
}

export function StoryCard({ story, sourceNames, sample }: Props) {
  const [open, setOpen] = useState(false);
  const detailsId = useId();
  // Real logos come with the company watchlist; until then, an initial does the job.
  const initial = (story.companies[0] ?? story.countries[0] ?? story.category)[0].toUpperCase();
  const mood = story.mood && MOODS[story.mood];

  return (
    <article
      className="rounded-3xl bg-raised"
      style={{ "--cat": `var(--cat-${story.category})` } as CSSProperties}
    >
      <h3>
        <button
          type="button"
          aria-expanded={open}
          aria-controls={detailsId}
          onClick={() => setOpen(!open)}
          className="flex w-full gap-4 rounded-3xl p-5 text-left -outline-offset-3 sm:gap-5 sm:p-6"
        >
          <span
            aria-hidden
            className="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-(--cat) font-display text-2xl font-bold text-ground sm:size-14"
          >
            {initial}
          </span>
          <span className="min-w-0 flex-1">
            <span className="flex flex-wrap items-center gap-x-3 gap-y-1 text-base font-normal">
              <span className="font-semibold text-(--cat) capitalize">{story.category}</span>
              <Label kind={story.label} />
              {story.work_relevant && <span className="text-soft">Relevant to work</span>}
            </span>
            <span className="mt-1.5 block font-display text-[1.375rem] leading-snug font-semibold text-balance sm:text-2xl">
              {story.headline}
            </span>
            <span className="mt-2 block max-w-[62ch] font-normal text-soft">
              <span className="font-semibold text-ink">Why it matters: </span>
              {story.why_it_matters}
            </span>
          </span>
          <ChevronDown
            aria-hidden
            className={`mt-1 size-6 shrink-0 text-soft transition-transform ${open ? "rotate-180" : ""}`}
          />
        </button>
      </h3>

      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            id={detailsId}
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25 }}
            className="overflow-hidden"
          >
            <div className="space-y-5 px-5 pt-1 pb-6 sm:pr-6 sm:pl-[6.25rem]">
              <p className="max-w-[62ch]">{story.summary}</p>
              {mood && (
                <div>
                  <h4 className="font-semibold">What people are saying</h4>
                  <p>
                    <span aria-hidden>{mood.emoji} </span>
                    {mood.words}. {story.mood_reason}
                  </p>
                </div>
              )}
              {story.countries.length > 0 && (
                <div>
                  <h4 className="font-semibold">Where</h4>
                  <p>{story.countries.join(", ")}</p>
                </div>
              )}
              <div>
                <h4 className="font-semibold">
                  {sample ? "Sources (sample links, no real article)" : "Sources"}
                </h4>
                <ul className="mt-1 flex flex-wrap gap-x-5">
                  {story.sources.map((s) => (
                    <li key={s.url}>
                      <a
                        href={s.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 py-1.5 text-dawn underline underline-offset-4"
                      >
                        {sourceNames[s.source] ?? s.source}
                        <ExternalLink aria-hidden className="size-4" />
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </article>
  );
}

function Label({ kind }: { kind: Story["label"] }) {
  const border = kind === "rumour" ? "border-dashed border-ink" : "border-line";
  return <span className={`rounded-full border px-2.5 text-ink ${border}`}>{LABELS[kind]}</span>;
}
