import type { Metadata } from "next";
import { listProjects, listRaises } from "@/lib/data";
import { query } from "@/lib/db";
import { usd } from "@/lib/format";
import { RULES, RULE_ORDER } from "@/lib/rules";

export const metadata: Metadata = { title: "Market overview", description: "Every tracked raise in one view, with how many projects each number is based on." };
export const revalidate = 300;

const COLOR_CLS = { red: "text-red", green: "text-green", info: "text-muted" } as const;

export default async function MarketPage() {
  const [projects, raises, flagRows] = await Promise.all([
    listProjects(),
    listRaises(),
    query<{ rule_id: string; triggered: unknown; n: unknown }>("SELECT rule_id, triggered, COUNT(*) AS n FROM flags GROUP BY rule_id, triggered"),
  ]);
  const n = projects.length;
  const raised = raises.filter((r) => r.raisedUsd !== null);
  const totalRaised = raised.reduce((s, r) => s + (r.raisedUsd ?? 0), 0);
  const withMarket = projects.filter((p) => !p.noPool).length;
  const byPad = Object.entries(
    projects.reduce<Record<string, number>>((acc, p) => ({ ...acc, [p.launchpad]: (acc[p.launchpad] ?? 0) + 1 }), {}),
  );
  const stats = (id: string) => {
    const rows = flagRows.filter((r) => r.rule_id === id);
    const count = (t: boolean | null) => rows.filter((r) => (r.triggered === null ? null : Boolean(Number(r.triggered))) === t).reduce((s, r) => s + Number(r.n), 0);
    return { yes: count(true), no: count(false), unknown: count(null) };
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Market overview</h1>
      <p className="max-w-3xl text-muted">Every number says how many projects it rests on. Unknowns are counted, never dropped.</p>
      <div className="grid gap-3 sm:grid-cols-4">
        <Tile label="Projects tracked" value={String(n)} sub={byPad.map(([k, v]) => `${k} ${v}`).join(" · ")} />
        <Tile label="Total raised" value={usd(totalRaised, { compact: true })} sub={`from ${raised.length} of ${raises.length} raises with a known amount`} />
        <Tile label="Have a market" value={`${withMarket} of ${n}`} sub="a DEX pool was found" />
        <Tile label="Live or upcoming raises" value={String(raises.filter((r) => r.status === "live" || r.status === "upcoming").length)} sub="no launchpad feed connected yet" />
      </div>
      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Flags across all projects</h2>
        <table className="w-full max-w-3xl text-left text-sm">
          <thead className="text-muted"><tr><th className="py-1">Flag or note</th><th>Triggered</th><th>Checked, not found</th><th>Unknown</th></tr></thead>
          <tbody className="tabular divide-y divide-border">
            {RULE_ORDER.map((id) => {
              const r = RULES[id];
              const s = stats(id);
              return (
                <tr key={id}>
                  <th scope="row" className={`py-2 font-medium ${r ? COLOR_CLS[r.color] : ""}`}>{r?.title ?? id}</th>
                  <td>{s.yes} of {n}</td><td>{s.no} of {n}</td><td className="text-grey">{s.unknown} of {n}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>
    </div>
  );
}

function Tile({ label, value, sub }: { label: string; value: string; sub: string }) {
  return (
    <div className="rounded-xl border border-border bg-surface p-3">
      <p className="text-xs text-muted">{label}</p>
      <p className="tabular text-2xl font-semibold">{value}</p>
      <p className="text-xs text-muted">{sub}</p>
    </div>
  );
}
