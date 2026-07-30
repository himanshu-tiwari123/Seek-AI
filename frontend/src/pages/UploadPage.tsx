import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { JobProgress } from "../components/JobProgress";
import { UploadDropzone } from "../components/UploadDropzone";
import { getJob, uploadFile, type Job, type Video } from "../lib/api";

export function UploadPage() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [video, setVideo] = useState<Video | null>(null);
  const [job, setJob] = useState<Job | null>(null);

  useEffect(() => {
    if (!job || job.status === "ready" || job.status === "failed") return;
    const id = window.setInterval(() => {
      void getJob(job.id)
        .then(setJob)
        .catch((err: Error) => setError(err.message));
    }, 2000);
    return () => window.clearInterval(id);
  }, [job]);

  const onFile = async (file: File) => {
    setBusy(true);
    setError(null);
    try {
      const res = await uploadFile(file);
      setVideo(res.video);
      setJob(res.job);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="animate-rise mx-auto max-w-3xl px-5 py-12">
      <h1 className="font-display text-4xl font-extrabold tracking-tight text-ink">Upload</h1>
      <p className="mt-3 text-ink-soft">
        Files enter a visible FIFO queue. On this laptop, Whisper runs on CPU — short clips are best.
      </p>

      <div className="mt-8">
        <UploadDropzone disabled={busy} onFile={(f) => void onFile(f)} />
      </div>

      {error && <p className="mt-4 text-sm text-danger">{error}</p>}

      {video && (
        <div className="mt-6 rounded-2xl border border-line bg-paper/70 px-4 py-3 text-sm">
          <span className="font-semibold text-ink">{video.original_filename}</span>
          <span className="text-ink-soft"> · queued for indexing</span>
        </div>
      )}

      {job && (
        <div className="mt-6 space-y-4">
          <JobProgress job={job} />
          {job.status === "ready" && (
            <Link
              to={`/search?video=${job.video_id}`}
              className="inline-flex rounded-xl bg-teal-deep px-4 py-2 text-sm font-semibold text-paper hover:bg-teal"
            >
              Search this video
            </Link>
          )}
        </div>
      )}
    </section>
  );
}
