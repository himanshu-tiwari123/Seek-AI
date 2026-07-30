import type { FormEvent } from "react";

interface Props {
  value: string;
  loading?: boolean;
  onChange: (v: string) => void;
  onSubmit: () => void;
}

export function SearchBar({ value, loading, onChange, onSubmit }: Props) {
  const handle = (e: FormEvent) => {
    e.preventDefault();
    onSubmit();
  };

  return (
    <form onSubmit={handle} className="flex flex-col gap-3 sm:flex-row">
      <input
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder='Try “database scaling” or “where they talk about sharding”'
        className="min-w-0 flex-1 rounded-xl border border-line bg-paper px-4 py-3 text-ink outline-none ring-teal/30 transition placeholder:text-ink-soft/70 focus:ring-2"
      />
      <button
        type="submit"
        disabled={loading || !value.trim()}
        className="rounded-xl bg-teal-deep px-6 py-3 font-semibold text-paper transition hover:bg-teal disabled:cursor-not-allowed disabled:opacity-50"
      >
        {loading ? "Searching…" : "Search"}
      </button>
    </form>
  );
}
