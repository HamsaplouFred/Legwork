import { query, ts } from "./db";

export type ChangeRow = {
  id: number;
  slug: string;
  name: string;
  key: string;
  category: string;
  kind: string;
  sourceUrl: string;
  at: string | null;
  changed: boolean; // false = first time we recorded this fact
};

// shortcut: diffs evidence rows by (project, key); a real change engine (epic #2) stores events and alerts on them.
export async function recentChanges(limit = 150): Promise<ChangeRow[]> {
  const rows = await query<{
    id: number; slug: string; name: string; key: string; category: string; kind: string;
    source_url: string; fetched_at: unknown; prior: unknown;
  }>(
    `SELECT e.id, p.slug, p.name, e.key, e.category, e.kind, e.source_url, e.fetched_at,
       (SELECT COUNT(*) FROM evidence e2 WHERE e2.project_id = e.project_id AND e2.key = e.key AND e2.fetched_at < e.fetched_at) AS prior
     FROM evidence e JOIN projects p ON p.id = e.project_id
     ORDER BY e.fetched_at DESC, e.id DESC LIMIT ?`,
    [limit],
  );
  return rows.map((r) => ({
    id: Number(r.id), slug: r.slug, name: r.name, key: r.key, category: r.category, kind: r.kind,
    sourceUrl: r.source_url, at: ts(r.fetched_at), changed: Number(r.prior) > 0,
  }));
}
