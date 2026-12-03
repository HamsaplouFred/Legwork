import type { Metadata } from "next";
import Link from "next/link";
import { CoverageBars, FlagCounts, Source, Unknown } from "@/components/ui";
import { getProject, liquidityOf, projectOptions, runwayOf, type ProjectDetail } from "@/lib/data";
import { count, date, usd } from "@/lib/format";
import { RULES } from "@/lib/rules";

export const metadata: Metadata = {
  title: "Compare projects",
  description: "Compare the evidence behind up to three onchain startup raises side by side.",
};

const MAX = 3;

function Column({ p, now }: { p: ProjectDetail; now: Date }) {
  const { liq, noPool } = liquidityOf(p.latest);
  const runway = runwayOf(p.latest);
  const holders = p.latest.get("market.holder_count");
  const dex = p.latest.get("market.dexscreener");
  const valuation = p.latest.get("market.valuation_usd");
  const fdv = dex?.value.fdv_usd ?? valuation?.value.value;
  const triggered = p.flags.filter((f) => f.color !== "info" && f.triggered === true);
  const red = triggered.filter((f) => f.color === "red").length;
  const green = triggered.filter((f) => f.color === "green").length;
  const unknown = p.flags.filter((f) => f.color !== "info" && f.triggered === null).length;
  return (
    <section aria-labelledby={`c-${p.slug}`} className="min-w-0 rounded-xl border border-border bg-surface p-4">
      <h2 id={`c-${p.slug}`} className="text-lg font-semibold">
        <Link href={`/p/${p.slug}`} className="text-text hover:text-accent">
          {p.name}
        </Link>{" "}
        {p.ticker && <span className="text-sm text-muted">${p.ticker}</span>}
      </h2>
      <p className="mb-3 text-xs text-muted">
        {p.launchpad.name} · launched {date(p.launchDate)}
      </p>
      <CoverageBars coverage={p.coverage} showReasons />
      <dl className="mt-4 space-y-1 text-sm">
        <div className="flex justify-between gap-2">
          <dt className="text-muted">Liquidity</dt>
          <dd className="tabular">
            {noPool ? "No pool" : liq.value !== null ? usd(liq.value, { compact: true }) : <Unknown />}
            <Source url={liq.sourceUrl} checkedAt={liq.checkedAt} now={now} />
          </dd>
        </div>
        <div className="flex justify-between gap-2">
          <dt className="text-muted">Valuation / raised</dt>
          <dd className="tabular">
            {fdv != null ? usd(Number(fdv), { compact: true }) : "Unknown"} / {p.raised !== null ? usd(p.raised, { compact: true }) : "Unknown"}
          </dd>
        </div>
        <div className="flex justify-between gap-2">
          <dt className="text-muted">Runway</dt>
          <dd className="tabular">
            {runway.value !== null ? `${runway.value} mo${runway.companyReported ? " (claim)" : ""}` : <Unknown />}
            <Source url={runway.sourceUrl} checkedAt={runway.checkedAt} now={now} />
          </dd>
        </div>
        <div className="flex justify-between gap-2">
          <dt className="text-muted">Holders</dt>
          <dd className="tabular">
            {holders ? count(Number(holders.value.value)) : <Unknown />}
            <Source url={holders?.sourceUrl} checkedAt={holders?.lastCheckedAt} now={now} />
          </dd>
        </div>
        <div className="flex justify-between gap-2">
          <dt className="text-muted">Flags</dt>
          <dd>
            <FlagCounts red={red} green={green} unknown={unknown} />
          </dd>
        </div>
      </dl>
      <h3 className="mt-4 mb-1 text-sm font-semibold">Triggered flags</h3>
      {triggered.length === 0 ? (
        <p className="text-sm text-muted">None.</p>
      ) : (
        <ul className="space-y-1 text-sm">
          {triggered.map((f) => (
            <li key={f.ruleId} className={f.color === "red" ? "text-red" : "text-green"}>
              <span aria-hidden="true">{f.color === "red" ? "✕ " : "✓ "}</span>
              <span className="sr-only">{f.color === "red" ? "Red flag: " : "Green flag: "}</span>
              {RULES[f.ruleId]?.title ?? f.ruleId}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default async function ComparePage(props: PageProps<"/compare">) {
  const sp = await props.searchParams;
  const raw = Array.isArray(sp.p) ? sp.p.join(",") : (sp.p ?? "");
  const slugs = [...new Set(raw.split(",").map((s) => s.trim()).filter(Boolean))].slice(0, MAX);
  const [options, ...projects] = await Promise.all([projectOptions(), ...slugs.map((s) => getProject(s))]);
  const found = projects.filter((p): p is ProjectDetail => p !== null);
  const now = new Date();

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-semibold">Compare</h1>
      <p className="text-muted">Pick up to three projects to see their evidence side by side.</p>
      <form action="/compare" method="get" className="grid gap-2 rounded-xl border border-border bg-surface p-3 sm:grid-cols-4">
        {[0, 1, 2].map((i) => (
          <label key={i} className="flex flex-col gap-1 text-sm">
            <span className="text-muted">Project {i + 1}</span>
            <select name="p" defaultValue={slugs[i] ?? ""} className="rounded-md border border-border bg-bg px-2 py-1.5 text-text">
              <option value="">None</option>
              {options.map((o) => (
                <option key={o.slug} value={o.slug}>
                  {o.name}
                </option>
              ))}
            </select>
          </label>
        ))}
        <button type="submit" className="self-end rounded-md bg-accent px-3 py-2 text-sm font-medium text-bg">
          Compare
        </button>
      </form>
      {found.length === 0 ? (
        <p className="text-sm text-muted">Choose projects above to compare them.</p>
      ) : (
        <div className={`grid gap-4 ${found.length === 2 ? "md:grid-cols-2" : found.length === 3 ? "md:grid-cols-3" : ""}`}>
          {found.map((p) => (
            <Column key={p.slug} p={p} now={now} />
          ))}
        </div>
      )}
      {slugs.length > found.length && <p className="text-sm text-red">Some projects in the link weren&apos;t found.</p>}
    </div>
  );
}
