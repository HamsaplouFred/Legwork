/**
 * People across projects. The collectors store one `people` row per project listing, so the same
 * founder can appear as several rows; here they are joined by a published identity (GitHub login,
 * then X handle, then LinkedIn URL). Nothing is inferred: two rows join only on an exact link.
 */
import { allFlags, latestByKey, toItem, type EvidenceDb } from "./data";
import { bool, json, query, ts } from "./db";
import type { EvidenceItem } from "./types";

export type PersonRow = {
  id: number;
  name: string;
  github: string | null;
  xHandle: string | null;
  linkedin: string | null;
  anonymous: boolean | null;
  deployers: string[]; // the listing's token deployer wallet(s): launchpad claim and onchain check
  role: string;
  sourceUrl: string;
  projectId: number;
  slug: string;
  projectName: string;
  status: string;
  launchDate: string | null;
};

export type PersonProject = {
  id: number;
  slug: string;
  name: string;
  role: string;
  status: string;
  launchDate: string | null;
  sourceUrl: string;
  red: number | null; // null = flags not computed
  green: number | null;
};

export type PersonGroup = {
  key: string;
  name: string;
  ids: number[];
  github: string | null;
  xHandle: string | null;
  linkedin: string | null;
  anonymous: boolean | null; // true only when a project filed them as pseudonymous
  sharedDeployers: string[]; // wallets that deployed 2+ of this person's listings
  projects: PersonProject[];
};

const clean = (s: string | null) => (s ? s.trim().toLowerCase().replace(/\/+$/, "") : null);

export function personKey(r: Pick<PersonRow, "id" | "github" | "xHandle" | "linkedin">): string {
  if (r.github) return `gh-${clean(r.github)}`;
  if (r.xHandle) return `x-${clean(r.xHandle)}`;
  if (r.linkedin) return `li-${clean(r.linkedin)!.split("/").filter(Boolean).at(-1)}`;
  return `id-${r.id}`;
}

/**
 * Join rows that share any published link, so a founder listed with GitHub on one raise and only X
 * on another still joins. Rows with no link join only when the same name sits on listings whose
 * token came from the same deployer wallet: the name alone is never enough.
 */
export function groupPeople(rows: PersonRow[]): PersonGroup[] {
  const parent = rows.map((_, i) => i);
  const find = (i: number): number => (parent[i] === i ? i : (parent[i] = find(parent[i]!)));
  const seen = new Map<string, number>();
  rows.forEach((r, i) => {
    const sameWallet = r.deployers.map((d) => `dep:${d}:${r.name.trim().toLowerCase()}`);
    for (const link of [r.github && `gh:${clean(r.github)}`, r.xHandle && `x:${clean(r.xHandle)}`, r.linkedin && `li:${clean(r.linkedin)}`, ...sameWallet]) {
      if (!link) continue;
      const j = seen.get(link);
      if (j === undefined) seen.set(link, i);
      else parent[find(i)] = find(j);
    }
  });
  const groups = new Map<number, PersonRow[]>();
  rows.forEach((r, i) => groups.set(find(i), [...(groups.get(find(i)) ?? []), r]));
  return [...groups.values()].map((rs) => {
    const head = rs[0]!;
    const pick = (f: (r: PersonRow) => string | null) => rs.map(f).find(Boolean) ?? null;
    const first = { id: head.id, github: pick((r) => r.github), xHandle: pick((r) => r.xHandle), linkedin: pick((r) => r.linkedin) };
    const projects = new Map<number, PersonProject>();
    for (const r of rs) {
      if (!projects.has(r.projectId))
        projects.set(r.projectId, { id: r.projectId, slug: r.slug, name: r.projectName, role: r.role, status: r.status, launchDate: r.launchDate, sourceUrl: r.sourceUrl, red: null, green: null });
    }
    return {
      key: personKey(first),
      name: head.name,
      sharedDeployers: [...new Set(rs.flatMap((r) => r.deployers))].filter(
        (d) => new Set(rs.filter((r) => r.deployers.includes(d)).map((r) => r.projectId)).size > 1,
      ),
      anonymous: rs.some((r) => r.anonymous === true) ? true : null,
      ids: [...new Set(rs.map((r) => r.id))],
      ...first,
      projects: [...projects.values()].sort((a, b) => (b.launchDate ?? "").localeCompare(a.launchDate ?? "")),
    };
  });
}

/** Deployer wallets per project: the launchpad's claim and the onchain check (token.deployer). */
async function deployersByProject(): Promise<Map<number, string[]>> {
  const [claimed, checked] = await Promise.all([
    query<{ id: number; deployer_wallet: string }>("SELECT id, deployer_wallet FROM projects WHERE deployer_wallet IS NOT NULL"),
    query<{ project_id: number; value_json: unknown }>("SELECT project_id, value_json FROM evidence WHERE key = 'token.deployer'"),
  ]);
  const out = new Map<number, Set<string>>();
  const add = (id: number, a: unknown) => {
    if (typeof a === "string" && a) out.set(id, new Set([...(out.get(id) ?? []), a]));
  };
  claimed.forEach((r) => add(Number(r.id), r.deployer_wallet));
  checked.forEach((r) => add(Number(r.project_id), json<{ address?: string }>(r.value_json, {}).address));
  return new Map([...out].map(([k, v]) => [k, [...v]]));
}

export async function listPeople(): Promise<PersonGroup[]> {
  const [rows, flags, deployers] = await Promise.all([
    query<Record<string, unknown>>(
      `SELECT pe.id, pe.display_name, pe.is_anonymous, pe.github_username, pe.x_handle, pe.linkedin_url, pp.role, pp.source_url,
              p.id AS project_id, p.slug, p.name AS project_name, p.status, CAST(p.launch_date AS TEXT) AS launch_day
       FROM project_people pp JOIN people pe ON pe.id = pp.person_id JOIN projects p ON p.id = pp.project_id
       WHERE p.status IN ('active', 'inactive', 'liquidated') ORDER BY pe.id`,
    ),
    allFlags(),
    deployersByProject(),
  ]);
  const groups = groupPeople(
    rows.map((r) => ({
      id: Number(r.id),
      name: String(r.display_name),
      github: (r.github_username as string) ?? null,
      xHandle: (r.x_handle as string) ?? null,
      linkedin: (r.linkedin_url as string) ?? null,
      anonymous: bool(r.is_anonymous),
      deployers: deployers.get(Number(r.project_id)) ?? [],
      role: String(r.role),
      sourceUrl: String(r.source_url),
      projectId: Number(r.project_id),
      slug: String(r.slug),
      projectName: String(r.project_name),
      status: String(r.status),
      launchDate: ts(r.launch_day),
    })),
  );
  return groups.map((g) => ({
    ...g,
    projects: g.projects.map((p) => {
      const f = flags.get(p.id);
      if (!f) return p;
      return { ...p, red: f.filter((x) => x.color === "red" && x.triggered === true).length, green: f.filter((x) => x.color === "green" && x.triggered === true).length };
    }),
  }));
}

export type PersonPost = { url: string; text: string; postedAt: string | null; likes: number | null; topic: string | null; projectSlug: string | null };

/** Other tokens the deployer wallet of one of this person's listings created (onchain), with market status. */
export type DeployerRecord = {
  slug: string;
  projectName: string;
  deployer: string;
  others: { mint: string; poolFound: boolean | null; liquidityUsd: number | null }[];
  scanned: number;
  capped: boolean;
  sourceUrl: string;
  checkedAt: string | null;
};

export type PersonDetail = PersonGroup & { latest: Map<string, EvidenceItem>; posts: PersonPost[]; deployerRecords: DeployerRecord[] };

async function deployerRecords(projects: PersonProject[]): Promise<DeployerRecord[]> {
  if (projects.length === 0) return [];
  const marks = projects.map(() => "?").join(", ");
  const rows = await query<EvidenceDb>(
    `SELECT * FROM evidence WHERE project_id IN (${marks}) AND key IN ('token.deployer_mints', 'token.deployer_mints_market') ORDER BY last_checked_at, id`,
    projects.map((p) => p.id),
  );
  const items = rows.map(toItem);
  return projects.flatMap((p) => {
    const mine = latestByKey(items.filter((_, i) => Number(rows[i]!.project_id) === p.id));
    const mints = mine.get("token.deployer_mints");
    if (!mints) return [];
    const market = (mine.get("token.deployer_mints_market")?.value.mints ?? {}) as Record<string, { pool_found?: boolean; liquidity_usd?: number | null }>;
    const list = (mints.value.other_mints ?? []) as string[];
    return [{
      slug: p.slug,
      projectName: p.name,
      deployer: String(mints.value.deployer ?? ""),
      others: list.map((m) => ({ mint: m, poolFound: market[m]?.pool_found ?? null, liquidityUsd: market[m]?.liquidity_usd ?? null })),
      scanned: Number(mints.value.scanned_tx ?? 0),
      capped: Boolean(mints.value.capped),
      sourceUrl: mints.sourceUrl,
      checkedAt: mints.lastCheckedAt,
    }];
  });
}

export async function getPerson(key: string): Promise<PersonDetail | null> {
  const group = (await listPeople()).find((g) => g.key === key);
  if (!group) return null;
  const marks = group.ids.map(() => "?").join(", ");
  const [evidence, posts, records] = await Promise.all([
    query<EvidenceDb>(
      `SELECT * FROM evidence WHERE person_id IN (${marks}) AND category = 'team' ORDER BY last_checked_at, id`,
      group.ids,
    ),
    group.xHandle
      ? // shortcut: empty until the posts table exists (migration 0003); drop the catch once every database has it
        query<Record<string, unknown>>(
          `SELECT po.url, po.text, po.posted_at, po.likes, po.topic, p.slug FROM posts po LEFT JOIN projects p ON p.id = po.project_id
           WHERE LOWER(po.author_handle) = ? ORDER BY po.posted_at DESC LIMIT 25`,
          [group.xHandle.toLowerCase()],
        ).catch(() => [])
      : Promise.resolve([]),
    deployerRecords(group.projects),
  ]);
  return {
    ...group,
    latest: latestByKey(evidence.map(toItem)),
    deployerRecords: records,
    posts: posts.map((p) => ({
      url: String(p.url),
      text: String(p.text),
      postedAt: ts(p.posted_at),
      likes: p.likes == null ? null : Number(p.likes),
      topic: (p.topic as string) ?? null,
      projectSlug: (p.slug as string) ?? null,
    })),
  };
}

/** Map of project slug -> the other projects each of its people is on, for the project page. */
export function otherProjectsOf(groups: PersonGroup[], slug: string): Map<number, { key: string; others: PersonProject[] }> {
  const out = new Map<number, { key: string; others: PersonProject[] }>();
  for (const g of groups) {
    if (!g.projects.some((p) => p.slug === slug)) continue;
    for (const id of g.ids) out.set(id, { key: g.key, others: g.projects.filter((p) => p.slug !== slug) });
  }
  return out;
}
