import type { SearchHit } from "../lib/api";
import { formatTime } from "../lib/format";

interface Props {
  results: SearchHit[];
  activeIndex: number | null;
  onSelect: (hit: SearchHit, index: number) => void;
}

export function SearchResults({ results, activeIndex, onSelect }: Props) {
  if (!results.length) {
    return (
      <p className="animate-fade text-sm text-ink-soft">
        No results yet. Index a video first, then search in natural language.
      </p>
    );
  }

  return (
    <ul className="space-y-3">
      {results.map((hit, index) => {
        const active = activeIndex === index;
        return (
          <li key={`${hit.video_id}-${hit.chunk_index}-${index}`} className="animate-rise">
            <button
              type="button"
              onClick={() => onSelect(hit, index)}
              className={[
                "w-full rounded-xl border px-4 py-3 text-left transition",
                active
                  ? "border-teal bg-teal/10"
                  : "border-line bg-paper/70 hover:border-teal/50 hover:bg-paper",
              ].join(" ")}
            >
              <div className="flex items-center justify-between gap-3">
                <span className="font-display text-sm font-bold text-teal-deep">
                  {formatTime(hit.start_time)} → {formatTime(hit.end_time)}
                </span>
                <span className="text-xs tabular-nums text-ink-soft">
                  score {(hit.score * 100).toFixed(1)}%
                </span>
              </div>
              <p className="mt-2 line-clamp-3 text-sm leading-relaxed text-ink">
                {hit.text}
              </p>
            </button>
          </li>
        );
      })}
    </ul>
  );
}
