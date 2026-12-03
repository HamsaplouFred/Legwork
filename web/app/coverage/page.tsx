import type { Metadata } from "next";
import Link from "next/link";
import { CATEGORY_LABEL, CoverageBars } from "@/components/ui";
import { listProjects } from "@/lib/data";
import { CATEGORIES } from "@/lib/types";

export const metadata: Metadata = { title: "Coverage", description: "How much we have checked for every project, and what is still unknown." };
export const revalidate = 300;

export default async function CoveragePage() {
  const projects = await listProjects();
  const n = projects.length;
  const tally = CATEGORIES.map((c) => {
    const s = projects.map((p) => p.coverage?.scores[c] ?? null);
    return { c, two: s.filter((x) => x === 2).length, one: s.filter((x) => x === 1).length, zero: s.filter((x) => x === 0).length, unknown: s.filter((x) => x === null).length };
  });
  const gaps = [...projects].sort((a, b) => countUnknown(b) - countUnknown(a)).slice(0, 15);
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Coverage</h1>
      <p className="max-w-3xl text-muted">What we&apos;ve checked across all {n} projects. &quot;?&quot; means not checked yet; it never counts as 0.</p>
      <table className="w-full max-w-2xl text-left text-sm">
        <thead className="text-muted">
          <tr><th className="py-1">Area</th><th>2</th><th>1</th><th>0</th><th>? Unknown</th></tr>
        </thead>
        <tbody className="tabular divide-y divide-border">
          {tally.map((t) => (
            <tr key={t.c}>
              <th scope="row" className="py-2 font-medium">{CATEGORY_LABEL[t.c]}</th>
              <td>{t.two} of {n}</td><td>{t.one} of {n}</td><td>{t.zero} of {n}</td>
              <td className={t.unknown ? "text-grey" : ""}>{t.unknown} of {n}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Biggest gaps</h2>
        <ul className="divide-y divide-border rounded-xl border border-border">
          {gaps.map((p) => (
            <li key={p.slug} className="flex items-center justify-between gap-3 px-3 py-2 text-sm">
              <Link href={`/p/${p.slug}`} className="font-medium text-text hover:text-accent">{p.name}</Link>
              <span className="flex items-center gap-3"><span className="text-xs text-muted">{countUnknown(p)} unknown</span><CoverageBars coverage={p.coverage} compact /></span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function countUnknown(p: { coverage: { scores: Record<string, number | null> } | null }): number {
  return p.coverage ? Object.values(p.coverage.scores).filter((s) => s === null).length : CATEGORIES.length;
}
