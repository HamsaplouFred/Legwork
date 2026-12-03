import Link from "next/link";
import { ProjectsTable } from "@/components/ProjectsTable";
import { Tunnel } from "@/components/Tunnel";
import { Source, Unknown } from "@/components/ui";
import { freshness, listProjects, listRaises, rank, type RaiseRow } from "@/lib/data";
import { ago, date, usd } from "@/lib/format";

export const revalidate = 300;

function RaiseList({ title, rows, empty, now }: { title: string; rows: RaiseRow[]; empty: React.ReactNode; now: Date }) {
  return (
    <div className="panel">
      <h3 className="mb-2 text-sm font-semibold">
        {title} <span className="font-normal text-muted">({rows.length})</span>
      </h3>
      {rows.length === 0 ? (
        <p className="text-sm text-muted">{empty}</p>
      ) : (
        <ul className="max-h-80 space-y-2 overflow-y-auto pr-1 text-sm">
          {rows.map((r) => (
            <li key={`${r.slug}-${r.status}`} className="flex flex-wrap items-baseline justify-between gap-x-2">
              <span>
                <Link href={`/p/${r.slug}`} className="font-medium text-text hover:text-accent">
                  {r.name}
                </Link>{" "}
                <span className="text-xs text-muted">{r.launchpad}</span>
              </span>
              <span className="tabular text-xs text-muted">
                {r.raisedUsd !== null && <>raised {usd(r.raisedUsd, { compact: true })}</>}
                {r.capUsd !== null && <> · cap {usd(r.capUsd, { compact: true })}</>}
                {r.committedUsd !== null && <> · committed {usd(r.committedUsd, { compact: true })}</>}
                {r.oversubscriptionX !== null && <> · {r.oversubscriptionX}x</>}
                {r.endsAt ? <> · {r.status === "closed" ? "closed" : "ends"} {date(r.endsAt)}</> : <> · <Unknown>date not recorded</Unknown></>}
                <Source url={r.sourceUrl} checkedAt={r.fetchedAt} now={now} />
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default async function DiscoverPage() {
  const now = new Date();
  const [projects, raises, fresh] = await Promise.all([listProjects(), listRaises(), freshness()]);
  const live = raises.filter((r) => r.status === "live");
  const upcoming = raises.filter((r) => r.status === "upcoming");
  const closed = raises.filter((r) => r.status === "closed" || r.status === "failed");
  const noFeed = "No launchpad feed is connected yet. MetaDAO and Star both forbid automated access, so we're asking them for permission. See About.";

  return (
    <div className="space-y-8">
      <Tunnel
        projects={rank(projects).map(({ slug, name, ticker, launchpad, launchpadSlug, category, raiseDate, red, green, unknown }) => ({
          slug, name, ticker, launchpad, launchpadSlug, category, raiseDate, red, green, unknown,
        }))}
      />
      <section aria-labelledby="hero-h" className="space-y-2">
        <h2 id="hero-h" className="page-title">
          Onchain startup raises, with the receipts
        </h2>
        <p className="max-w-3xl text-muted">
          Every Solana startup raise we track, across launchpads, and what can actually be verified about each one: team, code,
          product, token and treasury. Every fact links to its source. Unknown means we couldn&apos;t verify it, never that it
          passed.
        </p>
        <p className="text-xs text-muted">Data last checked {ago(fresh, now)}.</p>
      </section>

      <section aria-labelledby="raises-h">
        <h2 id="raises-h" className="section-title mb-4">
          Raises calendar
        </h2>
        <div className="grid gap-3 md:grid-cols-3">
          <RaiseList title="Live now" rows={live} empty={noFeed} now={now} />
          <RaiseList title="Upcoming" rows={upcoming} empty={noFeed} now={now} />
          <RaiseList title="Closed" rows={closed} empty="No closed raises recorded." now={now} />
        </div>
      </section>

      <section aria-labelledby="projects-h">
        <h2 id="projects-h" className="section-title mb-4">
          All projects
        </h2>
        <ProjectsTable rows={rank(projects)} nowIso={now.toISOString()} />
      </section>
    </div>
  );
}
