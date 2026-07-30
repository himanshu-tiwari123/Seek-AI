import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listLibrary, type VideoWithJob } from "../lib/api";
import { formatBytes, formatTime, stageLabel } from "../lib/format";

export function LibraryPage() {
  const [items, setItems] = useState<VideoWithJob[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = () => {
    setLoading(true);
    void listLibrary()
      .then(setItems)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    refresh();
    const id = window.setInterval(refresh, 4000);
    return () => window.clearInterval(id);
  }, []);

  return (
    <section className="animate-rise mx-auto max-w-6xl px-5 py-12">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-4xl font-extrabold tracking-tight text-ink">Library</h1>
          <p className="mt-3 text-ink-soft">
            Every upload and its queue / processing state — second uploads show as Queued (#2).
          </p>
        </div>
        <Link
          to="/upload"
          className="rounded-xl bg-ink px-4 py-2 text-sm font-semibold text-paper hover:bg-ink-soft"
        >
          New upload
        </Link>
      </div>

      {error && <p className="mt-6 text-sm text-danger">{error}</p>}
      {loading && !items.length && <p className="mt-8 text-sm text-ink-soft">Loading…</p>}

      <ul className="mt-8 space-y-3">
        {items.map((item) => {
          const job = item.job;
          return (
            <li
              key={item.id}
              className="animate-fade flex flex-col gap-3 rounded-2xl border border-line bg-paper/75 px-5 py-4 sm:flex-row sm:items-center sm:justify-between"
            >
              <div>
                <p className="font-semibold text-ink">{item.original_filename}</p>
                <p className="mt-1 text-sm text-ink-soft">
                  {formatBytes(item.size_bytes)}
                  {item.duration_seconds != null && ` · ${formatTime(item.duration_seconds)}`}
                </p>
                {job && (
                  <p className="mt-2 text-sm">
                    <span
                      className={
                        job.status === "ready"
                          ? "text-teal-deep"
                          : job.status === "failed"
                            ? "text-danger"
                            : "text-ink-soft"
                      }
                    >
                      {job.status === "queued" && job.queue_position
                        ? `Queued (#${job.queue_position})`
                        : job.message ?? stageLabel(job.stage)}
                    </span>
                    <span className="text-ink-soft"> · {job.progress_pct}%</span>
                  </p>
                )}
              </div>
              {job?.status === "ready" && (
                <Link
                  to={`/search?video=${item.id}`}
                  className="shrink-0 rounded-lg border border-line px-3 py-2 text-sm font-semibold hover:border-teal"
                >
                  Search
                </Link>
              )}
            </li>
          );
        })}
      </ul>

      {!loading && !items.length && (
        <p className="mt-10 text-ink-soft">
          Nothing here yet.{" "}
          <Link to="/upload" className="font-semibold text-teal-deep underline">
            Upload your first clip
          </Link>
          .
        </p>
      )}
    </section>
  );
}
