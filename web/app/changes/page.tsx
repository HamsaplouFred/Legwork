import type { Metadata } from "next";
import Link from "next/link";
import { Source } from "@/components/ui";
import { recentChanges } from "@/lib/changes";
import { date } from "@/lib/format";

export const metadata: Metadata = { title: "What changed", description: "The newest facts we recorded or saw change, across every tracked project." };
export const revalidate = 300;

export default async function ChangesPage() {
  const now = new Date();
  const rows = await recentChanges();
  const changed = rows.filter((r) => r.changed).length;
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">What changed</h1>
      <p className="max-w-3xl text-muted">
        The newest {rows.length} facts we recorded, newest first. <strong className="text-text">{changed}</strong> of them changed
        a value we already had; the rest are first records. Telegram alerts (/watch, /unwatch, /raises, /digest) will send these
        for the projects you watch. <span className="text-xs">(Not live yet: needs the bot token.)</span>
      </p>
      <ul className="divide-y divide-border rounded-xl border border-border">
        {rows.map((r) => (
          <li key={r.id} className="flex flex-wrap items-baseline gap-x-3 px-3 py-2 text-sm">
            <span className="tabular w-24 shrink-0 text-xs text-muted">{r.at ? date(r.at) : "?"}</span>
            <span className={`w-20 shrink-0 text-xs ${r.changed ? "text-accent" : "text-muted"}`}>{r.changed ? "Changed" : "First record"}</span>
            <Link href={`/p/${r.slug}#ev-${r.id}`} className="font-medium text-text hover:text-accent">{r.name}</Link>
            <span className="text-muted">{r.category} · {r.key}</span>
            <span className="text-xs text-muted">{r.kind}</span>
            <Source url={r.sourceUrl} checkedAt={r.at} now={now} />
          </li>
        ))}
      </ul>
    </div>
  );
}
