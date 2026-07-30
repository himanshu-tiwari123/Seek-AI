import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { SearchBar } from "../components/SearchBar";
import { SearchResults } from "../components/SearchResults";
import { VideoPlayer } from "../components/VideoPlayer";
import { listLibrary, searchVideos, type SearchHit, type VideoWithJob } from "../lib/api";

export function SearchPage() {
  const [params] = useSearchParams();
  const filterVideo = params.get("video") ?? undefined;

  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<SearchHit[]>([]);
  const [active, setActive] = useState<number | null>(null);
  const [seekTo, setSeekTo] = useState<number | null>(null);
  const [library, setLibrary] = useState<VideoWithJob[]>([]);

  useEffect(() => {
    void listLibrary()
      .then(setLibrary)
      .catch(() => undefined);
  }, []);

  const activeHit = active != null ? results[active] : null;
  const activeVideoId = activeHit?.video_id ?? filterVideo ?? null;

  const contentType = useMemo(() => {
    if (!activeVideoId) return null;
    return library.find((v) => v.id === activeVideoId)?.content_type ?? null;
  }, [activeVideoId, library]);

  const runSearch = async () => {
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    setActive(null);
    setSeekTo(null);
    try {
      const res = await searchVideos(query.trim(), filterVideo);
      setResults(res.results);
      if (res.results[0]) {
        setActive(0);
        setSeekTo(res.results[0].start_time);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="animate-rise mx-auto max-w-6xl px-5 py-12">
      <h1 className="font-display text-4xl font-extrabold tracking-tight text-ink">Search</h1>
      <p className="mt-3 max-w-2xl text-ink-soft">
        Ask in natural language. Click a hit and the player seeks to that timestamp.
        {filterVideo && (
          <span className="mt-1 block text-sm text-teal-deep">Filtering to one video.</span>
        )}
      </p>

      <div className="mt-8">
        <SearchBar
          value={query}
          loading={loading}
          onChange={setQuery}
          onSubmit={() => void runSearch()}
        />
      </div>
      {error && <p className="mt-3 text-sm text-danger">{error}</p>}

      <div className="mt-10 grid gap-8 lg:grid-cols-[1.15fr_0.85fr]">
        <VideoPlayer videoId={activeVideoId} seekTo={seekTo} contentType={contentType} />
        <div>
          <h2 className="font-display text-lg font-bold text-ink">Moments</h2>
          <div className="mt-4">
            <SearchResults
              results={results}
              activeIndex={active}
              onSelect={(hit, index) => {
                setActive(index);
                setSeekTo(hit.start_time);
              }}
            />
          </div>
        </div>
      </div>
    </section>
  );
}
