"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import type { ProjectSummaryRow } from "@/lib/types";
import { ago, date, usd } from "@/lib/format";
import { CoverageBars, FlagCounts, Source, Unknown } from "./ui";
import { WatchButton } from "./WatchButton";
import { useWatchlist } from "./watchlist";

type Filters = {
  q: string;
  launchpad: string;
  category: string;
  publicCode: boolean;
  raising: boolean;
  belowRaise: boolean;
  watching: boolean;
};

const INITIAL: Filters = { q: "", launchpad: "", category: "", publicCode: false, raising: false, belowRaise: false, watching: false };

export function ProjectsTable({ rows, nowIso }: { rows: ProjectSummaryRow[]; nowIso: string }) {
  const now = useMemo(() => new Date(nowIso), [nowIso]);
  const [f, setF] = useState<Filters>(INITIAL);
  const [watchlist] = useWatchlist();
  const launchpads = useMemo(() => [...new Set(rows.map((r) => r.launchpad))].sort(), [rows]);

  const shown = rows.filter((r) => {
    const q = f.q.trim().toLowerCase();
    if (q && !r.name.toLowerCase().includes(q) && !(r.ticker ?? "").toLowerCase().includes(q.replace(/^\$/, ""))) return false;
    if (f.launchpad && r.launchpad !== f.launchpad) return false;
    if (f.category && r.category !== f.category) return false;
    if (f.publicCode && !r.hasPublicCode) return false;
    if (f.raising && !r.raisingNow) return false;
    if (f.belowRaise && !r.belowRaise) return false;
    if (f.watching && !watchlist.includes(r.slug)) return false;
    return true;
  });

  const set = <K extends keyof Filters>(k: K, v: Filters[K]) => setF((cur) => ({ ...cur, [k]: v }));

  return (
    <div>
      <form className="mb-4 grid gap-3 rounded-xl border border-border bg-surface p-3 sm:grid-cols-2 lg:grid-cols-4" onSubmit={(e) => e.preventDefault()} role="search" aria-label="Filter projects">
        <label className="flex flex-col gap-1 text-sm sm:col-span-2 lg:col-span-1">
          <span className="text-muted">Search name or ticker</span>
          <input
            type="search"
            value={f.q}
            onChange={(e) => set("q", e.target.value)}
            placeholder="e.g. Umbra or $CARS"
            className="rounded-md border border-border bg-bg px-2 py-1.5 text-text"
          />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          <span className="text-muted">Launchpad</span>
          <select value={f.launchpad} onChange={(e) => set("launchpad", e.target.value)} className="rounded-md border border-border bg-bg px-2 py-1.5 text-text">
            <option value="">All launchpads</option>
            {launchpads.map((l) => (
              <option key={l}>{l}</option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm">
          <span className="text-muted">Category</span>
          <select value={f.category} onChange={(e) => set("category", e.target.value)} className="rounded-md border border-border bg-bg px-2 py-1.5 text-text">
            <option value="">All categories</option>
            <option value="utility">Utility</option>
            <option value="other">Other</option>
          </select>
        </label>
        <fieldset className="flex flex-wrap gap-x-4 gap-y-1 text-sm sm:col-span-2 lg:col-span-4">
          <legend className="sr-only">Show only</legend>
          {(
            [
              ["publicCode", "Has public code"],
              ["raising", "Raising now"],
              ["belowRaise", "Trading below raise"],
              ["watching", "My watchlist"],
            ] as const
          ).map(([k, label]) => (
            <label key={k} className="inline-flex min-h-8 items-center gap-2">
              <input type="checkbox" checked={f[k]} onChange={(e) => set(k, e.target.checked)} className="size-4 accent-[var(--accent)]" />
              {label}
            </label>
          ))}
        </fieldset>
      </form>

      <p className="mb-2 text-sm text-muted" aria-live="polite">
        Showing {shown.length} of {rows.length} projects. Sorted by evidence coverage (for sorting only: each bar measures how much
        verifiable evidence exists, not quality).
      </p>

      {/* Phones: cards */}
      <ul className="space-y-3 md:hidden">
        {shown.map((r) => (
          <li key={r.slug} className="rounded-xl border border-border bg-surface p-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <Link href={`/p/${r.slug}`} className="font-medium text-text no-underline">
                  {r.name}
                </Link>{" "}
                {r.ticker && <span className="text-sm text-muted">${r.ticker}</span>}
                <p className="text-xs text-muted">
                  {r.launchpad} · checked {ago(r.lastChecked, now)}
                </p>
              </div>
              <WatchButton slug={r.slug} name={r.name} />
            </div>
            <div className="mt-2 flex items-center justify-between gap-2">
              <CoverageBars coverage={r.coverage} compact />
              <FlagCounts red={r.red} green={r.green} unknown={r.unknown} />
            </div>
            <dl className="mt-2 grid grid-cols-3 gap-2 text-xs">
              <div>
                <dt className="text-muted">Liquidity</dt>
                <dd className="tabular">{r.noPool ? "No pool" : r.liquidity.value !== null ? usd(r.liquidity.value, { compact: true }) : <Unknown />}</dd>
              </div>
              <div>
                <dt className="text-muted">Runway</dt>
                <dd className="tabular">{r.runway.value !== null ? `${r.runway.value} mo${r.runway.companyReported ? "*" : ""}` : <Unknown />}</dd>
              </div>
              <div>
                <dt className="text-muted">Last push</dt>
                <dd>{r.lastPush.value ? date(r.lastPush.value) : <Unknown />}</dd>
              </div>
            </dl>
          </li>
        ))}
      </ul>

      {/* Tablets and up: table */}
      <div className="hidden overflow-x-auto rounded-xl border border-border md:block">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">Tracked projects with evidence coverage, flags and key numbers</caption>
          <thead className="bg-surface-2 text-xs text-muted">
            <tr>
              <th scope="col" className="px-3 py-2"><span className="sr-only">Watch</span></th>
              <th scope="col" className="px-3 py-2">Project</th>
              <th scope="col" className="px-3 py-2">Coverage</th>
              <th scope="col" className="px-3 py-2">Flags</th>
              <th scope="col" className="px-3 py-2">Last code push</th>
              <th scope="col" className="px-3 py-2">Runway</th>
              <th scope="col" className="px-3 py-2">Liquidity</th>
              <th scope="col" className="px-3 py-2">Launchpad</th>
              <th scope="col" className="px-3 py-2">Checked</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {shown.map((r) => (
              <tr key={r.slug} className="bg-surface">
                <td className="px-3 py-2"><WatchButton slug={r.slug} name={r.name} /></td>
                <th scope="row" className="px-3 py-2 font-normal">
                  <Link href={`/p/${r.slug}`} className="font-medium text-text no-underline hover:text-accent">
                    {r.name}
                  </Link>
                  {r.ticker && <span className="ml-1 text-xs text-muted">${r.ticker}</span>}
                </th>
                <td className="px-3 py-2"><CoverageBars coverage={r.coverage} compact /></td>
                <td className="px-3 py-2"><FlagCounts red={r.red} green={r.green} unknown={r.unknown} /></td>
                <td className="px-3 py-2">
                  {r.lastPush.value ? <>{date(r.lastPush.value)}<Source url={r.lastPush.sourceUrl} checkedAt={r.lastPush.checkedAt} now={now} /></> : <Unknown />}
                </td>
                <td className="tabular px-3 py-2">
                  {r.runway.value !== null ? (
                    <>
                      {r.runway.value} mo{r.runway.companyReported && <abbr title="Company-reported (a claim, not verified)">*</abbr>}
                      <Source url={r.runway.sourceUrl} checkedAt={r.runway.checkedAt} now={now} />
                    </>
                  ) : (
                    <Unknown />
                  )}
                </td>
                <td className="tabular px-3 py-2">
                  {r.noPool ? (
                    <>No pool<Source url={r.liquidity.sourceUrl} checkedAt={r.liquidity.checkedAt} now={now} /></>
                  ) : r.liquidity.value !== null ? (
                    <>{usd(r.liquidity.value, { compact: true })}<Source url={r.liquidity.sourceUrl} checkedAt={r.liquidity.checkedAt} now={now} /></>
                  ) : (
                    <Unknown />
                  )}
                </td>
                <td className="px-3 py-2">{r.launchpad}</td>
                <td className="px-3 py-2 text-xs text-muted">{ago(r.lastChecked, now)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-muted">* Company-reported runway: a claim, not something we verified.</p>
    </div>
  );
}
