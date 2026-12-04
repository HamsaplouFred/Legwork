import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { BoreHead } from "@/components/BoreHead";
import { TrackRecord } from "@/components/TrackRecord";
import { Card, Source, Unknown } from "@/components/ui";
import { ago, count, date } from "@/lib/format";
import { getPerson, type PersonDetail } from "@/lib/people";
import { TOPIC_LABEL } from "@/lib/radar";
import type { EvidenceItem } from "@/lib/types";

export const revalidate = 300;

export async function generateStaticParams(): Promise<{ key: string }[]> {
  return [];
}

export async function generateMetadata(props: PageProps<"/people/[key]">): Promise<Metadata> {
  const p = await getPerson((await props.params).key);
  if (!p) return { title: "Person not found" };
  return {
    title: `${p.name}: track record`,
    description: `${p.name} is named on ${p.projects.length} tracked raise${p.projects.length === 1 ? "" : "s"}. GitHub, X and every raise, with sources.`,
    alternates: { canonical: `/people/${p.key}` },
  };
}

const byPrefix = (p: PersonDetail, prefix: string): EvidenceItem[] => [...p.latest.values()].filter((i) => i.key.startsWith(prefix));
const str = (v: unknown): string | null => (typeof v === "string" && v.trim() ? v.trim() : null);

function GitHubHistory({ p, now }: { p: PersonDetail; now: Date }) {
  const acct = byPrefix(p, "team.github_account:")[0];
  const repos = byPrefix(p, "team.github_top_repos:")[0];
  const commits = byPrefix(p, "team.commits_to_project:");
  if (!acct) return <p className="text-sm">{p.github ? <Unknown>Not checked yet</Unknown> : "No GitHub account was published for this person."}</p>;
  if (acct.value.exists === false) return <p className="text-sm">GitHub account {p.github} no longer exists. <Source url={acct.sourceUrl} checkedAt={acct.lastCheckedAt} now={now} /></p>;
  const v = acct.value;
  const says = [str(v.company) && `works at ${str(v.company)}`, str(v.bio), str(v.location)].filter(Boolean);
  const top = (repos?.value.repos ?? []) as { name: string; stars: number; created_at: string | null; pushed_at: string | null }[];
  return (
    <div className="space-y-3 text-sm">
      <p>
        Account <span className="font-mono">{String(v.login)}</span> since {date(str(v.created_at))}, {count(Number(v.public_repos ?? 0))} public repos
        {v.followers != null && `, ${count(Number(v.followers))} followers`}.
        <Source url={acct.sourceUrl} checkedAt={acct.lastCheckedAt} now={now} />
      </p>
      {says.length > 0 && (
        <p>
          <span className="text-muted">They say on GitHub (claim, not checked): </span>
          {says.join(" · ")}
        </p>
      )}
      {repos && top.length === 0 && <p className="text-muted">No public repos of their own (forks only, or none).</p>}
      {top.length > 0 && (
        <>
          <h3 className="font-semibold">Their own repos, most starred</h3>
          <ul className="space-y-1">
            {top.map((r) => (
              <li key={r.name}>
                <a href={`https://github.com/${r.name}`} target="_blank" rel="noopener noreferrer nofollow" className="font-mono">
                  {r.name}
                </a>
                <span className="text-muted">
                  {" "}
                  · ★ {count(r.stars)} · started {date(r.created_at)} · last push {date(r.pushed_at)}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
      {commits.map((c) => (
        <p key={c.key} className="text-muted">
          {c.value.in_any === true
            ? `Commits to the project's repos: ${(c.value.repos as { repo: string; contributions: number }[]).map((r) => `${r.repo} (${r.contributions})`).join(", ")}`
            : c.value.in_any === false
              ? `Not among the contributors of ${String(c.value.checked_repos)} project repos checked.`
              : "Contributions to the project not determined."}
          <Source url={c.sourceUrl} checkedAt={c.lastCheckedAt} now={now} />
        </p>
      ))}
    </div>
  );
}

function Background({ p, now }: { p: PersonDetail; now: Date }) {
  const filed = byPrefix(p, "team.prior_experience:");
  return (
    <div className="space-y-2 text-sm">
      {p.anonymous && <p>Works under a pseudonym, as the project itself states in its filing. We never try to identify them.</p>}
      {filed.length === 0 ? (
        <p>
          <Unknown>No background filed</Unknown> No project or launchpad page we read describes this person&apos;s earlier work.
        </p>
      ) : (
        filed.map((f) => (
          <p key={f.key}>
            <span className="text-muted">What the project filed (claim, not checked): </span>
            {String(f.value.text)}
            <Source url={f.sourceUrl} checkedAt={f.lastCheckedAt} now={now} />
          </p>
        ))
      )}
    </div>
  );
}

function XHistory({ p, now }: { p: PersonDetail; now: Date }) {
  const acct = byPrefix(p, "team.x_account:")[0];
  return (
    <div className="space-y-3 text-sm">
      {!p.xHandle ? (
        <p>No X account was published for this person.</p>
      ) : acct ? (
        <p>
          @{String(acct.value.handle)}: {count(Number(acct.value.followers))} followers, joined {date(str(acct.value.created_at))}.
          <Source url={acct.sourceUrl} checkedAt={acct.lastCheckedAt} now={now} />
          {str(acct.value.bio) && (
            <span className="block">
              <span className="text-muted">Bio (claim, not checked): </span>
              {str(acct.value.bio)}
            </span>
          )}
        </p>
      ) : (
        <p>
          <a href={`https://x.com/${p.xHandle}`} target="_blank" rel="noopener noreferrer nofollow">@{p.xHandle}</a> <Unknown>Account not checked yet</Unknown>
        </p>
      )}
      {p.posts.length > 0 && (
        <>
          <h3 className="font-semibold">Their recent posts ({p.posts.length}, what they say, not checked)</h3>
          <ul className="space-y-2">
            {p.posts.map((x) => (
              <li key={x.url}>
                {x.topic && <span className="mr-1 rounded border border-border px-1 text-xs text-muted">{TOPIC_LABEL[x.topic] ?? x.topic}</span>}
                {x.text.length > 280 ? `${x.text.slice(0, 277)}…` : x.text}{" "}
                <a href={x.url} target="_blank" rel="noopener noreferrer nofollow" className="text-muted">
                  {ago(x.postedAt, now)}
                </a>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

export default async function PersonPage(props: PageProps<"/people/[key]">) {
  const p = await getPerson((await props.params).key);
  if (!p) notFound();
  const now = new Date();
  const links = [
    p.xHandle && { label: `@${p.xHandle}`, href: `https://x.com/${p.xHandle}` },
    p.github && { label: `GitHub ${p.github}`, href: `https://github.com/${p.github}` },
    p.linkedin && { label: "LinkedIn", href: p.linkedin },
  ].filter((l): l is { label: string; href: string } => Boolean(l));
  return (
    <article>
      <BoreHead
        title={p.name}
        lede={
          <>
            Named as team on {p.projects.length} tracked raise{p.projects.length === 1 ? "" : "s"}. Only links a project or launchpad
            published; we never try to identify pseudonymous founders.{" "}
            {links.map((l) => (
              <a key={l.href} href={l.href} target="_blank" rel="noopener noreferrer nofollow" className="mr-3">
                {l.label}
              </a>
            ))}
          </>
        }
        readings={[
          ["Raises", String(p.projects.length)],
          ["Still active", `${p.projects.filter((x) => x.status === "active").length} of ${p.projects.length}`],
          ["Posts stored", String(p.posts.length)],
        ]}
      />
      <Card title="Raises" id="raises">
        <TrackRecord projects={p.projects} />
        <p className="mt-3 text-xs text-muted">
          Where each listing came from:{" "}
          {p.projects.map((x) => (
            <Source key={x.slug} url={x.sourceUrl} />
          ))}
        </p>
      </Card>
      <Card title="Background" id="background">
        <Background p={p} now={now} />
      </Card>
      <Card title="Code" id="code">
        <GitHubHistory p={p} now={now} />
      </Card>
      <Card title="X" id="x">
        <XHistory p={p} now={now} />
      </Card>
    </article>
  );
}
