"use client";

import { Bar, BarChart, CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const axis = { stroke: "var(--muted)", fontSize: 11 };

/** Weekly commits (all of the project's repos), with a line at the token launch week. */
export function CommitChart({ data, launchWeek }: { data: { week: string; commits: number }[]; launchWeek: string | null }) {
  const total = data.reduce((s, d) => s + d.commits, 0);
  return (
    <figure>
      <div className="h-48 w-full" role="img" aria-label={`Weekly commits over the last ${data.length} weeks: ${total} in total.`}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
            <CartesianGrid stroke="var(--border)" vertical={false} />
            <XAxis dataKey="week" tick={axis} tickFormatter={(w: string) => w.slice(5)} minTickGap={24} />
            <YAxis tick={axis} allowDecimals={false} />
            <Tooltip
              contentStyle={{ background: "var(--surface-2)", border: "1px solid var(--border)", color: "var(--text)" }}
              labelFormatter={(w) => `Week of ${String(w)}`}
            />
            <Bar dataKey="commits" fill="var(--accent)" isAnimationActive={false} />
            {launchWeek && <ReferenceLine x={launchWeek} stroke="var(--red)" strokeDasharray="4 3" label={{ value: "launch", fill: "var(--muted)", fontSize: 11 }} />}
          </BarChart>
        </ResponsiveContainer>
      </div>
      <figcaption className="mt-1 text-xs text-muted">
        Commits per week from GitHub&apos;s commit activity, {total} in total.{launchWeek ? " Dashed line: token launch." : ""}
      </figcaption>
    </figure>
  );
}

/** Runway in months over time. Company-reported points are drawn separately from computed ones. */
export function RunwayChart({ data }: { data: { date: string; reported: number | null; computed: number | null }[] }) {
  return (
    <figure>
      <div className="h-40 w-full" role="img" aria-label={`Runway in months at ${data.length} points in time.`}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
            <CartesianGrid stroke="var(--border)" vertical={false} />
            <XAxis dataKey="date" tick={axis} minTickGap={24} />
            <YAxis tick={axis} />
            <Tooltip contentStyle={{ background: "var(--surface-2)", border: "1px solid var(--border)", color: "var(--text)" }} />
            <Line dataKey="reported" name="Company-reported" stroke="var(--muted)" strokeDasharray="4 3" dot isAnimationActive={false} connectNulls />
            <Line dataKey="computed" name="Computed onchain" stroke="var(--accent)" dot isAnimationActive={false} connectNulls />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <figcaption className="mt-1 text-xs text-muted">Dashed: company-reported (a claim). Solid: computed from onchain balances.</figcaption>
    </figure>
  );
}
