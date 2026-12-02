"use client";

import { useCallback, useEffect, useState } from "react";

const KEY = "receipts:watchlist";
const EVENT = "receipts:watchlist-changed";

/** Read the browser-only watchlist. Storage can be unavailable (private mode): never throws. */
export function readWatchlist(): string[] {
  try {
    const raw = window.localStorage.getItem(KEY);
    const parsed: unknown = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed.filter((x): x is string => typeof x === "string") : [];
  } catch {
    return [];
  }
}

function writeWatchlist(slugs: string[]): void {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(slugs));
  } catch {
    /* storage unavailable: the watchlist just won't persist */
  }
  window.dispatchEvent(new Event(EVENT));
}

export function useWatchlist(): [string[], (slug: string) => void] {
  const [list, setList] = useState<string[]>([]);
  useEffect(() => {
    const sync = () => setList(readWatchlist());
    sync();
    window.addEventListener(EVENT, sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener(EVENT, sync);
      window.removeEventListener("storage", sync);
    };
  }, []);
  const toggle = useCallback((slug: string) => {
    const cur = readWatchlist();
    writeWatchlist(cur.includes(slug) ? cur.filter((s) => s !== slug) : [...cur, slug]);
  }, []);
  return [list, toggle];
}
