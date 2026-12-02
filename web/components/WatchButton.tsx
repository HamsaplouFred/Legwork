"use client";

import { useWatchlist } from "./watchlist";

export function WatchButton({ slug, name, withLabel = false }: { slug: string; name: string; withLabel?: boolean }) {
  const [list, toggle] = useWatchlist();
  const on = list.includes(slug);
  return (
    <button
      type="button"
      onClick={() => toggle(slug)}
      aria-pressed={on}
      aria-label={withLabel ? `${on ? "Watching" : "Watch"} ${name}` : on ? `Watching ${name}, remove from watchlist` : `Watch ${name}`}
      className={`inline-flex min-h-8 min-w-8 items-center justify-center gap-1 rounded-md border border-border px-2 text-sm ${
        on ? "text-accent" : "text-muted"
      } hover:text-accent`}
    >
      <span aria-hidden="true">{on ? "★" : "☆"}</span>
      {withLabel && <span>{on ? "Watching" : "Watch"}</span>}
    </button>
  );
}
