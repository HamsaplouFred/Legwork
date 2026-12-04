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
      className={`btn-ghost ${on ? "is-on" : ""}`}
    >
      <span aria-hidden="true">{on ? "★" : "☆"}</span>
      {withLabel && <span>{on ? "Watching" : "Watch"}</span>}
    </button>
  );
}
