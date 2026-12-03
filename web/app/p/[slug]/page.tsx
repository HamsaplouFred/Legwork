import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { CommitChart, RunwayChart } from "@/components/LazyCharts";
import { Card, CoverageBars, FlagCounts, FlagList, Source, Unknown } from "@/components/ui";
import { WatchButton } from "@/components/WatchButton";
import { getProject, liquidityOf, runwayOf, type EvidenceItem, type ProjectDetail, type SummarySentence } from "@/lib/data";
import { ago, count, date, host, shortAddress, usd } from "@/lib/format";

export const revalidate = 300;

// Pages render on first visit and are then cached for 5 minutes (ISR), with no database needed at
// build time.
export async function generateStaticParams(): Promise<{ slug: string }[]> {
  return [];
}

export async function generateMetadata(props: PageProps<"/p/[slug]">): Promise<Metadata> {
  const { slug } = await props.params;
  const p = await getProject(slug);
  if (!p) return { title: "Project not found" };
  const ticker = p.ticker ? ` ($${p.ticker})` : "";
  const red = p.flags.filter((f) => f.color === "red" && f.triggered === true).length;
  const description = `${p.name}${ticker} on ${p.launchpad.name}: evidence coverage, ${red} red flag${red === 1 ? "" : "s"}, team, code, token and treasury, with a source for every fact.`;
  return {
    title: `${p.name}${ticker} evidence`,
    description,
    alternates: { canonical: `/p/${p.slug}` },
    openGraph: { title: `${p.name}${ticker} evidence`, description, type: "article" },
  };
}

// --- helpers --------------------------------------------------------------------------------

const v = (i: EvidenceItem | undefined, k: string): unknown => i?.value[k];

function Cites({ ids }: { ids: number[] }) {
  return (
    <>
      {ids.map((id) => (
        <a key={id} href={`#ev-${id}`} className="ml-1 rounded bg-surface-2 px-1 text-xs no-underline" aria-label={`${id} (evidence)`}>
          {id}
        </a>
      ))}
    </>
  );
}

function Sentences({ items }: { items: SummarySentence[] }) {
  if (!items.length) return <p className="text-sm text-muted">None.</p>;
  return (
    <ul className="list-disc space-y-1 pl-5 text-sm">
      {items.map((s, i) => (
        <li key={i}>
          {s.text}
          <Cites ids={s.evidence_ids} />
        </li>
      ))}
    </ul>
  );
}

function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-wrap justify-between gap-x-3 border-b border-border py-1.5 text-sm last:border-0">
      <dt className="text-muted">{label}</dt>
      <dd className="tabular text-right">{children}</dd>
    </div>
  );
}

function Ev({ item, children, now }: { item: EvidenceItem | undefined; children: React.ReactNode; now: Date }) {
  if (!item) return <Unknown />;
  return (
    <>
      {children}
      {item.kind === "claim" && <span className="ml-1 rounded border border-border px-1 text-xs text-muted">claim</span>}
      <Source url={item.sourceUrl} checkedAt={item.lastCheckedAt} now={now} />
    </>
  );
}

function weekOf(iso: string): string {
  const d = new Date(`${iso.slice(0, 10)}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() - d.getUTCDay()); // GitHub weeks start on Sunday
  return d.toISOString().slice(0, 10);
}

function jsonPreview(value: Record<string, unknown>): string {
  const s = JSON.stringify(value);
  return s.length > 160 ? `${s.slice(0, 157)}…` : s;
}

// --- sections -------------------------------------------------------------------------------

function Header({ p, now }: { p: ProjectDetail; now: Date }) {
  const links = [
    p.websiteUrl && { href: p.websiteUrl, label: host(p.websiteUrl) },
    p.appUrl && { href: p.appUrl, label: "App" },
    p.docsUrl && { href: p.docsUrl, label: "Docs" },
    p.xHandle && { href: `https://x.com/${p.xHandle}`, label: `@${p.xHandle}` },
    p.launchpad.url && { href: p.launchpad.url, label: `${p.launchpad.name} page` },
  ].filter(Boolean) as { href: string; label: string }[];
  const lastChecked = p.evidence.map((e) => e.lastCheckedAt ?? "").sort().at(-1);
  return (
    <header className="space-y-2">
      <p className="text-sm text-muted">
        <Link href="/">Discover</Link> / {p.launchpad.name}
      </p>
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold sm:text-3xl">
          {p.name} {p.ticker && <span className="text-muted">${p.ticker}</span>}
        </h1>
        <WatchButton slug={p.slug} name={p.name} withLabel />
        <button type="button" disabled className="min-h-8 rounded-md border border-border px-2 text-sm text-muted" title="Telegram alerts arrive in a later release">
          Get alerts (soon)
        </button>
      </div>
      <p className="text-sm text-muted">
        {p.category === "utility" ? "Utility" : "Other"} · launched {date(p.launchDate)} · evidence checked {ago(lastChecked, now)}
      </p>
      <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
        {links.map((l) => (
          <li key={l.href}>
            <a href={l.href} target="_blank" rel="noopener noreferrer nofollow">
              {l.label}
            </a>
          </li>
        ))}
        {p.mint && (
          <li>
            Mint{" "}
            <a href={`https://explorer.solana.com/address/${p.mint}`} target="_blank" rel="noopener noreferrer nofollow" className="font-mono" title={p.mint}>
              {shortAddress(p.mint)}
            </a>
          </li>
        )}
      </ul>
    </header>
  );
}

function SummarySection({ p }: { p: ProjectDetail }) {
  if (!p.summary) {
    return (
      <Card title="AI evidence summary" id="summary">
        <p className="text-sm text-muted">Not generated yet. Everything below is the underlying evidence.</p>
      </Card>
    );
  }
  const b = p.summary.body;
  return (
    <Card title="AI evidence summary" id="summary" aside={<span className="text-xs text-muted">{p.summary.model} · {date(p.summary.createdAt)}</span>}>
      <div className="space-y-3">
        <Sentences items={b.overview} />
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <h3 className="mb-1 text-sm font-semibold">What we checked</h3>
            <Sentences items={b.checks} />
          </div>
          <div>
            <h3 className="mb-1 text-sm font-semibold">What the team or launchpad says</h3>
            <Sentences items={b.claims} />
          </div>
        </div>
        {b.changes_since_last_month.length > 0 && (
          <div>
            <h3 className="mb-1 text-sm font-semibold">What changed since last month</h3>
            <Sentences items={b.changes_since_last_month} />
          </div>
        )}
        {b.unknowns.length > 0 && (
          <div>
            <h3 className="mb-1 text-sm font-semibold">Couldn&apos;t verify</h3>
            <ul className="list-disc pl-5 text-sm text-muted">
              {b.unknowns.map((u) => (
                <li key={u}>{u}</li>
              ))}
            </ul>
          </div>
        )}
        <p className="text-xs text-muted">Written by AI from the evidence below only. Each number links to the evidence it rests on. Not advice.</p>
      </div>
    </Card>
  );
}

function Team({ p, now }: { p: ProjectDetail; now: Date }) {
  const accounts = new Map(
    [...p.latest.values()].filter((i) => i.key.startsWith("team.github_account:")).map((i) => [String(i.value.login ?? "").toLowerCase(), i]),
  );
  return (
    <Card title="Team" id="team">
      {p.people.length === 0 ? (
        <p className="text-sm text-muted">No team members are named in public sources we checked.</p>
      ) : (
        <ul className="space-y-2 text-sm">
          {p.people.map((m) => {
            const acct = m.github ? accounts.get(m.github.toLowerCase()) : undefined;
            const commits = m.github ? p.latest.get(`team.commits_to_project:${m.github}`) : undefined;
            return (
              <li key={m.name}>
                <span className="font-medium">{m.name}</span> <span className="text-muted">({m.role})</span>
                <Source url={m.sourceUrl} />
                {m.xHandle && (
                  <a href={`https://x.com/${m.xHandle}`} className="ml-2" target="_blank" rel="noopener noreferrer nofollow">
                    @{m.xHandle}
                  </a>
                )}
                {acct && (
                  <p className="text-xs text-muted">
                    GitHub {String(acct.value.login)} since {date(String(acct.value.created_at ?? ""))}
                    {commits && <>; {commits.value.in_any === true ? "commits to the project's repos" : commits.value.in_any === false ? "not among the project's contributors" : "contributions not determined"}</>}
                    <Source url={acct.sourceUrl} checkedAt={acct.lastCheckedAt} now={now} />
                  </p>
                )}
              </li>
            );
          })}
        </ul>
      )}
      <p className="mt-2 text-xs text-muted">Only public, role-related links that the project or launchpad published. We never try to identify pseudonymous founders.</p>
    </Card>
  );
}

function Build({ p, now }: { p: ProjectDetail; now: Date }) {
  const repoItems = [...p.latest.values()].filter((i) => i.key.startsWith("code.repo:") && i.value.exists);
  const summary = p.latest.get("code.summary");
  const weeks = new Map<string, number>();
  for (const a of p.activity) weeks.set(a.weekStart, (weeks.get(a.weekStart) ?? 0) + a.commits);
  const chart = [...weeks.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([week, commits]) => ({ week, commits }));
  const launchWeek = p.launchDate ? weekOf(p.launchDate) : null;
  return (
    <Card title="Build" id="build">
      {repoItems.length === 0 && !summary ? (
        <p className="text-sm text-muted">No public code checked yet.</p>
      ) : (
        <div className="space-y-3">
          {repoItems.map((r) => {
            const name = String(r.value.full_name);
            const contrib = p.latest.get(`code.contributors:${name}`);
            const since = p.latest.get(`code.commits_since_launch:${name}`);
            const rel = p.latest.get(`code.releases:${name}`);
            return (
              <div key={r.key} className="rounded-lg border border-border p-2">
                <p className="mb-1 text-sm">
                  <a href={r.sourceUrl} target="_blank" rel="noopener noreferrer nofollow" className="font-mono">
                    {name}
                  </a>
                  {Boolean(r.value.fork) && <span className="ml-2 text-xs text-red">fork of {String(r.value.parent ?? "another repo")}</span>}
                </p>
                <dl>
                <Fact label="Created / last push">
                  {date(String(r.value.created_at ?? ""))} / {date(String(r.value.pushed_at ?? ""))}
                  <Source url={r.sourceUrl} checkedAt={r.lastCheckedAt} now={now} />
                </Fact>
                <Fact label="Contributors">
                  <Ev item={contrib} now={now}>{count(Number(v(contrib, "count")))}</Ev>
                </Fact>
                <Fact label="Commits since launch">
                  <Ev item={since} now={now}>{count(Number(v(since, "count")))}</Ev>
                </Fact>
                <Fact label="Releases (recent)">
                  <Ev item={rel} now={now}>{count(Number(v(rel, "recent_count")))}</Ev>
                </Fact>
                </dl>
              </div>
            );
          })}
          {summary && (
            <p className="text-sm">
              Research pass: {String(summary.value.text)}
              <Source url={summary.sourceUrl} checkedAt={summary.lastCheckedAt} now={now} />
            </p>
          )}
          {chart.length > 0 && <CommitChart data={chart} launchWeek={launchWeek && weeks.has(launchWeek) ? launchWeek : null} />}
        </div>
      )}
    </Card>
  );
}

function Product({ p, now }: { p: ProjectDetail; now: Date }) {
  const sites = [...p.latest.values()].filter((i) => i.key.startsWith("product.site:"));
  const apps = [...p.latest.values()].filter((i) => i.key.startsWith("traction.app_store:"));
  const tvl = [...p.latest.values()].filter((i) => i.key.startsWith("traction.defillama_tvl:"));
  const traction = p.latest.get("traction.summary");
  return (
    <Card title="Product and traction" id="product">
      <dl>
        {sites.map((s) => (
          <Fact key={s.key} label={s.key.split(":")[1] === "website" ? "Website" : s.key.split(":")[1] ?? "Site"}>
            <Ev item={s} now={now}>
              {s.value.up ? (s.value.placeholder ? "Placeholder page" : `Up (HTTP ${String(s.value.status)})`) : `Down (${String(s.value.status ?? s.value.error ?? "no response")})`}
            </Ev>
          </Fact>
        ))}
        {apps.map((a) => (
          <Fact key={a.key} label="App Store">
            <Ev item={a} now={now}>
              {a.value.found ? `${String(a.value.name)} v${String(a.value.version)}, updated ${date(String(a.value.current_version_released ?? ""))}` : "Not found"}
            </Ev>
          </Fact>
        ))}
        {tvl.map((t) => (
          <Fact key={t.key} label="TVL (DefiLlama)">
            <Ev item={t} now={now}>
              {usd(Number(t.value.tvl_usd))}
              {t.value.change_30d_pct !== null && t.value.change_30d_pct !== undefined && ` (${Number(t.value.change_30d_pct) > 0 ? "+" : ""}${String(t.value.change_30d_pct)}% in 30 days)`}
            </Ev>
          </Fact>
        ))}
      </dl>
      {traction && (
        <p className="mt-2 text-sm">
          {traction.kind === "claim" ? "Reported (claim): " : "Research pass: "}
          {String(traction.value.text)}
          <Source url={traction.sourceUrl} checkedAt={traction.lastCheckedAt} now={now} />
        </p>
      )}
      {sites.length + apps.length + tvl.length === 0 && !traction && <p className="text-sm text-muted">No product or usage evidence checked yet.</p>}
    </Card>
  );
}

function Token({ p, now }: { p: ProjectDetail; now: Date }) {
  const mint = p.latest.get("token.mint");
  const note = p.latest.get("token.authorities_note");
  const holders = p.latest.get("token.top_holders");
  const count_ = p.latest.get("market.holder_count");
  const dex = p.latest.get("market.dexscreener");
  const { liq, noPool } = liquidityOf(p.latest);
  const valuation = p.latest.get("market.valuation_usd");
  type Holder = { owner: string | null; pct: number; label: string | null };
  const top = (v(holders, "top") as Holder[] | undefined) ?? [];
  const authority = (k: "mint_authority" | "freeze_authority") => {
    const a = v(mint, k) as { address: string | null; label: string | null; is_pda: boolean | null } | undefined;
    if (!a) return null;
    if (!a.address) return "Revoked";
    return `${shortAddress(a.address)}${a.label ? ` (${a.label})` : a.is_pda ? " (program-controlled, unlabelled)" : " (unlabelled)"}`;
  };
  return (
    <Card title="Token and market" id="token">
      <dl>
        <Fact label="Mint authority">
          {mint ? <Ev item={mint} now={now}>{authority("mint_authority")}</Ev> : note ? <Ev item={note} now={now}>{note.value.mint_authority === "revoked" ? "Revoked" : note.value.mint_authority === "present" ? "Present" : "Unknown"}{note.value.mint_authority_label ? ` (${String(note.value.mint_authority_label)})` : ""}</Ev> : <Unknown />}
        </Fact>
        <Fact label="Freeze authority">
          {mint ? <Ev item={mint} now={now}>{authority("freeze_authority")}</Ev> : note ? <Ev item={note} now={now}>{note.value.freeze_authority_off ? "Revoked" : "Unknown"}</Ev> : <Unknown />}
        </Fact>
        <Fact label="Liquidity">
          {noPool ? <>No DEX pool found<Source url={liq.sourceUrl} checkedAt={liq.checkedAt} now={now} /></> : liq.value !== null ? <>{usd(liq.value)}<Source url={liq.sourceUrl} checkedAt={liq.checkedAt} now={now} /></> : <Unknown />}
        </Fact>
        <Fact label="FDV">
          {dex && v(dex, "fdv_usd") != null ? <Ev item={dex} now={now}>{usd(Number(v(dex, "fdv_usd")))}</Ev> : valuation ? <Ev item={valuation} now={now}>{usd(Number(v(valuation, "value")))} (valuation, research pass)</Ev> : <Unknown />}
        </Fact>
        <Fact label="Amount raised">{p.raised !== null ? usd(p.raised) : <Unknown />}</Fact>
        <Fact label="Holders">
          <Ev item={count_} now={now}>{count(Number(v(count_, "value")))}{v(count_, "at_least") ? "+" : ""}</Ev>
        </Fact>
        <Fact label="Top 10 holders (wallets only)">
          <Ev item={holders} now={now}>{String(v(holders, "top10_pct_wallets_only") ?? "")}% <span className="text-muted">({String(v(holders, "top10_pct_raw") ?? "")}% including pools and treasuries)</span></Ev>
        </Fact>
      </dl>
      {top.length > 0 && (
        <details className="mt-2 text-sm">
          <summary className="cursor-pointer">Largest holders, labelled</summary>
          <ol className="mt-1 list-decimal space-y-0.5 pl-5">
            {top.map((h, i) => (
              <li key={i} className="tabular">
                {h.pct}% · <span className="font-mono">{shortAddress(h.owner)}</span> · {h.label ?? "wallet"}
              </li>
            ))}
          </ol>
        </details>
      )}
    </Card>
  );
}

function Treasury({ p, now }: { p: ProjectDetail; now: Date }) {
  const runway = runwayOf(p.latest);
  const raised = p.latest.get("treasury.raised_usd");
  const points = p.treasurySnapshots
    .filter((s) => s.runway_months !== null && s.runway_months !== undefined)
    .map((s) => ({
      date: (s.ts ?? "").slice(0, 10),
      reported: s.runway_is_company_reported === 1 || s.runway_is_company_reported === true ? Number(s.runway_months) : null,
      computed: s.runway_is_company_reported === 1 || s.runway_is_company_reported === true ? null : Number(s.runway_months),
    }));
  const proposalEv = [...p.latest.values()].filter((i) => i.key.startsWith("treasury.proposal:"));
  return (
    <Card title="Treasury and governance" id="treasury">
      <dl>
        <Fact label="Runway">
          {runway.value !== null ? (
            <>
              {runway.value} months {runway.companyReported && <span className="rounded border border-border px-1 text-xs text-muted">claim: company-reported</span>}
              <Source url={runway.sourceUrl} checkedAt={runway.checkedAt} now={now} />
            </>
          ) : (
            <Unknown />
          )}
        </Fact>
        <Fact label="Raised">
          <Ev item={raised} now={now}>{usd(Number(v(raised, "value")))}</Ev>
        </Fact>
      </dl>
      {points.length > 1 && <RunwayChart data={points} />}
      <h3 className="mt-3 mb-1 text-sm font-semibold">Decisions</h3>
      {proposalEv.length === 0 ? (
        <p className="text-sm text-muted">No governance decisions recorded yet.</p>
      ) : (
        <ol className="space-y-1 text-sm">
          {proposalEv.map((e) => (
            <li key={e.key}>
              <span className="font-medium">{String(e.value.title)}</span> ({String(e.value.outcome ?? "outcome unknown")}
              {e.value.decided_at ? `, ${date(String(e.value.decided_at))}` : ""})
              {e.value.description ? <span className="text-muted">. {String(e.value.description)}</span> : null}
              <Source url={e.sourceUrl} checkedAt={e.lastCheckedAt} now={now} />
            </li>
          ))}
        </ol>
      )}
    </Card>
  );
}

function RawEvidence({ p, now }: { p: ProjectDetail; now: Date }) {
  const rows = [...p.evidence].reverse();
  return (
    <Card title={`Raw evidence (${rows.length})`} id="evidence">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <caption className="sr-only">Every evidence item, newest first</caption>
          <thead className="text-muted">
            <tr>
              <th scope="col" className="py-1 pr-2">#</th>
              <th scope="col" className="py-1 pr-2">Type</th>
              <th scope="col" className="py-1 pr-2">Key</th>
              <th scope="col" className="py-1 pr-2">Value</th>
              <th scope="col" className="py-1 pr-2">Source</th>
              <th scope="col" className="py-1">Checked</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {rows.map((e) => (
              <tr key={e.id} id={`ev-${e.id}`} className="align-top target:bg-surface-2">
                <td className="py-1 pr-2 tabular">{e.id}</td>
                <td className="py-1 pr-2">{e.kind}</td>
                <td className="py-1 pr-2 font-mono break-all">{e.key}</td>
                <td className="max-w-md py-1 pr-2 font-mono break-all">{jsonPreview(e.value)}</td>
                <td className="py-1 pr-2">
                  <a href={e.sourceUrl} target="_blank" rel="noopener noreferrer nofollow">
                    {host(e.sourceUrl)}
                  </a>
                </td>
                <td className="py-1 whitespace-nowrap text-muted">{ago(e.lastCheckedAt, now)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

// --- page -----------------------------------------------------------------------------------

export default async function ProjectPage(props: PageProps<"/p/[slug]">) {
  const { slug } = await props.params;
  const p = await getProject(slug);
  if (!p) notFound();
  const now = new Date();
  const red = p.flags.filter((f) => f.color === "red" && f.triggered === true).length;
  const green = p.flags.filter((f) => f.color === "green" && f.triggered === true).length;
  const unknown = p.flags.filter((f) => f.color !== "info" && f.triggered === null).length;

  return (
    <article className="space-y-5">
      <Header p={p} now={now} />
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)]">
        <Card title="Evidence coverage" id="coverage" aside={<Link href="/methodology" className="text-xs">How scoring works</Link>}>
          <CoverageBars coverage={p.coverage} showReasons />
          <p className="mt-3 text-xs text-muted">
            Each bar measures how much verifiable evidence exists (0 to 2), not how good the project is. A dashed bar means not checked yet; it never counts as 0.
          </p>
        </Card>
        <Card title="Flags" id="flags" aside={<FlagCounts red={red} green={green} unknown={unknown} />}>
          <FlagList flags={p.flags} />
        </Card>
      </div>
      <SummarySection p={p} />
      <div className="grid gap-5 lg:grid-cols-2">
        <Team p={p} now={now} />
        <Build p={p} now={now} />
        <Product p={p} now={now} />
        <Token p={p} now={now} />
      </div>
      <Treasury p={p} now={now} />
      <RawEvidence p={p} now={now} />
    </article>
  );
}
