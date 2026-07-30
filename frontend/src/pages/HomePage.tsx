import { Link } from "react-router-dom";

export function HomePage() {
  return (
    <section className="animate-rise mx-auto max-w-6xl px-5 py-16 sm:py-24">
      <p className="text-sm font-semibold uppercase tracking-[0.2em] text-teal-deep">
        Portfolio RAG system
      </p>
      <h1 className="font-display mt-4 max-w-3xl text-5xl font-extrabold leading-[1.05] tracking-tight text-ink sm:text-6xl">
        SeekAI
      </h1>
      <p className="mt-5 max-w-xl text-lg leading-relaxed text-ink-soft">
        Upload a talk. We transcribe, chunk, and embed it. Search in plain English — then jump
        straight to the moment that matches.
      </p>
      <div className="mt-10 flex flex-wrap gap-3">
        <Link
          to="/upload"
          className="rounded-xl bg-ink px-5 py-3 text-sm font-semibold text-paper transition hover:bg-ink-soft"
        >
          Upload media
        </Link>
        <Link
          to="/search"
          className="rounded-xl border border-line bg-paper/80 px-5 py-3 text-sm font-semibold text-ink transition hover:border-teal"
        >
          Try search
        </Link>
      </div>

      <div className="animate-rise-delay mt-16 grid gap-6 border-t border-line pt-10 sm:grid-cols-3">
        {[
          ["01", "Whisper + timestamps", "Local ASR with confidence filtering — no paid API."],
          ["02", "Overlap chunking", "30s windows, 10s overlap so phrases aren’t cut mid-thought."],
          ["03", "Seek to the hit", "Qdrant retrieval returns the exact start time for the player."],
        ].map(([n, title, body]) => (
          <div key={n}>
            <p className="font-display text-sm font-bold text-amber">{n}</p>
            <h2 className="mt-2 font-display text-lg font-bold text-ink">{title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-ink-soft">{body}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
