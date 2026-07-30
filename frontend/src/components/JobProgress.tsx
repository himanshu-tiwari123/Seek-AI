import type { Job } from "../lib/api";
import { stageLabel } from "../lib/format";

interface Props {
  job: Job;
}

export function JobProgress({ job }: Props) {
  const failed = job.status === "failed";
  const ready = job.status === "ready";

  return (
    <div className="animate-fade rounded-2xl border border-line bg-paper/80 p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-ink-soft">
            {failed ? "Failed" : ready ? "Ready" : "Processing"}
          </p>
          <p className="mt-1 font-medium text-ink">{job.message ?? stageLabel(job.stage)}</p>
          {job.queue_position != null && job.status === "queued" && (
            <p className="mt-1 text-sm text-teal-deep">Queue position #{job.queue_position}</p>
          )}
        </div>
        <span className="font-display text-2xl font-bold tabular-nums text-ink">
          {job.progress_pct}%
        </span>
      </div>

      <div className="mt-4 h-2 overflow-hidden rounded bg-paper-2">
        <div
          className={[
            "h-full rounded transition-all duration-500 ease-out",
            failed ? "bg-danger" : ready ? "bg-teal" : "bg-amber",
          ].join(" ")}
          style={{ width: `${Math.min(100, Math.max(0, job.progress_pct))}%` }}
        />
      </div>

      <p className="mt-3 text-xs uppercase tracking-wide text-ink-soft">
        stage · {stageLabel(job.stage)}
      </p>
      {job.error && <p className="mt-2 text-sm text-danger">{job.error}</p>}
    </div>
  );
}
