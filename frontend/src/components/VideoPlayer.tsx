import { useEffect, useRef } from "react";
import { mediaUrl } from "../lib/api";

interface Props {
  videoId: string | null;
  seekTo: number | null;
  contentType?: string | null;
}

export function VideoPlayer({ videoId, seekTo, contentType }: Props) {
  const mediaRef = useRef<HTMLVideoElement | HTMLAudioElement | null>(null);

  useEffect(() => {
    const el = mediaRef.current;
    if (!el || seekTo == null || Number.isNaN(seekTo)) return;

    const apply = () => {
      el.currentTime = Math.max(0, seekTo);
      void el.play().catch(() => undefined);
    };

    if (el.readyState >= 1) apply();
    else el.addEventListener("loadedmetadata", apply, { once: true });
  }, [seekTo, videoId]);

  if (!videoId) {
    return (
      <div className="flex aspect-video items-center justify-center rounded-2xl border border-line bg-ink text-sm text-paper/70">
        Pick a search result to load the moment
      </div>
    );
  }

  const isAudio = Boolean(contentType?.startsWith("audio/"));

  return (
    <div className="overflow-hidden rounded-2xl border border-line bg-ink shadow-[0_20px_50px_-30px_rgba(20,33,43,0.55)]">
      {isAudio ? (
        <div className="flex aspect-video flex-col items-center justify-center gap-6 bg-gradient-to-br from-ink to-ink-soft px-6">
          <p className="font-display text-lg text-paper/80">Audio playback</p>
          <audio
            ref={(node) => {
              mediaRef.current = node;
            }}
            controls
            className="w-full max-w-md"
            src={mediaUrl(videoId)}
          />
        </div>
      ) : (
        <video
          ref={(node) => {
            mediaRef.current = node;
          }}
          key={videoId}
          className="aspect-video w-full bg-black"
          controls
          src={mediaUrl(videoId)}
        />
      )}
    </div>
  );
}
