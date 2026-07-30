import { useCallback, useState, type DragEvent } from "react";

interface Props {
  disabled?: boolean;
  onFile: (file: File) => void;
}

export function UploadDropzone({ disabled, onFile }: Props) {
  const [over, setOver] = useState(false);

  const handleFiles = useCallback(
    (files: FileList | null) => {
      if (!files?.length || disabled) return;
      onFile(files[0]);
    },
    [disabled, onFile],
  );

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setOver(false);
    handleFiles(e.dataTransfer.files);
  };

  return (
    <label
      onDragOver={(e) => {
        e.preventDefault();
        setOver(true);
      }}
      onDragLeave={() => setOver(false)}
      onDrop={onDrop}
      className={[
        "block cursor-pointer rounded-2xl border-2 border-dashed px-6 py-14 text-center transition",
        over
          ? "border-teal bg-teal/10"
          : "border-line bg-paper/60 hover:border-teal/60 hover:bg-paper",
        disabled ? "pointer-events-none opacity-60" : "",
      ].join(" ")}
    >
      <input
        type="file"
        className="hidden"
        accept="video/*,audio/*,.mp4,.webm,.mov,.mkv,.mp3,.wav,.m4a,.ogg"
        disabled={disabled}
        onChange={(e) => handleFiles(e.target.files)}
      />
      <p className="font-display text-xl font-bold text-ink">Drop a video or audio file</p>
      <p className="mt-2 text-sm text-ink-soft">
        mp4, webm, mov, mp3, wav… max 100 MB · short clips work best on CPU
      </p>
      <span className="mt-6 inline-block rounded-md bg-ink px-4 py-2 text-sm font-semibold text-paper">
        Browse files
      </span>
    </label>
  );
}
