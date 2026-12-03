import Link from "next/link";
import { CATEGORIES, type Category, type Coverage, type FlagRow } from "@/lib/types";
import { ago, host } from "@/lib/format";
import { RULES, RULE_ORDER } from "@/lib/rules";

/** Small source link shown next to every number: where it came from and when it was checked. */
export function Source({ url, checkedAt, now }: { url: string | null | undefined; checkedAt?: string | null; now?: Date }) {
  if (!url) return null;
  const when = checkedAt ? `, checked ${ago(checkedAt, now)}` : "";
  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer nofollow"
      className="ml-1 inline-flex items-center align-baseline text-xs text-muted no-underline hover:text-accent"
      title={`Source: ${host(url)}${when}`}
      aria-label={`Source: ${host(url)}${when}`}
    >
      <svg aria-hidden="true" width="12" height="12" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6">
        <path d="M6 3H3v10h10v-3M9 2h5v5M14 2 7 9" />
      </svg>
    </a>
  );
}

export function Unknown({ children = "Unknown" }: { children?: React.ReactNode }) {
  return <span className="text-grey italic">{children}</span>;
}

export const CATEGORY_LABEL: Record<Category, string> = {
  traction: "Traction",
  build: "Build",
  runway: "Runway",
  market: "Market",
  safety: "Safety",
};

/** Five 0-2 bars. The number is always written out, so colour is never the only signal. Unknown = dashed outline + "?", never 0. */
export function CoverageBars({
  coverage,
  compact = false,
  showReasons = false,
}: {
  coverage: Coverage | null;
  compact?: boolean;
  showReasons?: boolean;
}) {
  if (!coverage) return <Unknown>Not scored yet</Unknown>;
  return (
    <dl className={compact ? "flex items-center gap-2.5" : "space-y-2"} aria-label="Evidence coverage, 0 to 2 per area">
      {CATEGORIES.map((c) => {
        const s = coverage.scores[c];
        return (
          <div key={c} className={compact ? "" : "grid grid-cols-[5rem_auto_1fr] items-start gap-x-3"}>
            <dt className={compact ? "sr-only" : "text-sm"}>{CATEGORY_LABEL[c]}</dt>
            <dd className={`flex items-center ${compact ? "gap-0.5" : "gap-1 pt-1"}`} title={`${CATEGORY_LABEL[c]}: ${s === null ? "unknown" : `${s} of 2`}`}>
              {[0, 1].map((i) => (
                <span
                  key={i}
                  aria-hidden="true"
                  className={`h-2 ${compact ? "w-2" : "w-5"} rounded-sm ${s === null ? "border border-dashed border-grey" : i < s ? "bg-accent" : "bg-bar-empty"}`}
                />
              ))}
              <span className={`tabular ${compact ? "sr-only" : "ml-1 text-xs text-muted"}`}>
                {compact ? `${CATEGORY_LABEL[c]} ` : ""}
                {s === null ? "? Unknown" : `${s}/2`}
              </span>
            </dd>
            {showReasons && <dd className="text-sm text-muted">{coverage.reasons[c] ?? ""}</dd>}
          </div>
        );
      })}
    </dl>
  );
}

const STATUS = {
  red: { true: { icon: "✕", label: "Red flag", cls: "text-red" }, false: { icon: "○", label: "red flag checked, not found", cls: "text-muted" } },
  green: { true: { icon: "✓", label: "Green flag", cls: "text-green" }, false: { icon: "○", label: "green flag checked, not found", cls: "text-muted" } },
  info: { true: { icon: "•", label: "Note", cls: "text-muted" }, false: { icon: "○", label: "note checked, not found", cls: "text-muted" } },
} as const;

const COLOR_ORDER = { red: 0, green: 1, info: 2 } as const;

/** Triggered flags first; "checked, not found" and "Unknown" fold away so the list stays short. */
export function FlagList({ flags, evidenceAnchor = true }: { flags: FlagRow[]; evidenceAnchor?: boolean }) {
  const order = new Map(RULE_ORDER.map((id, i) => [id, i]));
  const sort = (list: FlagRow[]) =>
    [...list].sort((a, b) => (COLOR_ORDER[a.color] - COLOR_ORDER[b.color]) || (order.get(a.ruleId) ?? 0) - (order.get(b.ruleId) ?? 0));
  const triggered = sort(flags.filter((f) => f.triggered === true));
  const notFound = sort(flags.filter((f) => f.triggered === false));
  const unknown = sort(flags.filter((f) => f.triggered === null));
  return (
    <div className="space-y-2">
      {triggered.length ? <FlagRows flags={triggered} evidenceAnchor={evidenceAnchor} /> : <p className="text-sm text-muted">No flags or notes triggered.</p>}
      {notFound.length > 0 && (
        <details>
          <summary className="cursor-pointer text-sm">Checked, not found ({notFound.length})</summary>
          <div className="mt-2"><FlagRows flags={notFound} evidenceAnchor={evidenceAnchor} /></div>
        </details>
      )}
      {unknown.length > 0 && (
        <details>
          <summary className="cursor-pointer text-sm">Unknown: not enough evidence yet ({unknown.length})</summary>
          <div className="mt-2"><FlagRows flags={unknown} evidenceAnchor={evidenceAnchor} /></div>
        </details>
      )}
    </div>
  );
}

function FlagRows({ flags, evidenceAnchor }: { flags: FlagRow[]; evidenceAnchor: boolean }) {
  return (
    <ul className="divide-y divide-border rounded-lg border border-border">
      {flags.map((f) => {
        const title = RULES[f.ruleId]?.title ?? f.ruleId;
        const st =
          f.triggered === null
            ? { icon: "?", label: "Unknown", cls: "text-grey" }
            : STATUS[f.color][f.triggered ? "true" : "false"];
        return (
          <li key={f.ruleId} className="flex gap-3 px-3 py-2">
            <span aria-hidden="true" className={`w-4 shrink-0 text-center font-mono ${st.cls}`}>
              {st.icon}
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-sm">
                <span className={`font-medium ${f.triggered === true ? st.cls : ""}`}>{title}</span>{" "}
                <span className="text-xs text-muted">({st.label})</span>
              </p>
              <p className="text-sm text-muted">
                {f.detail}
                {evidenceAnchor && f.evidenceIds.length > 0 && (
                  <span className="ml-1">
                    {f.evidenceIds.slice(0, 4).map((id) => (
                      <a key={id} href={`#ev-${id}`} className="ml-1 text-xs" aria-label={`[${id}] evidence`}>
                        [{id}]
                      </a>
                    ))}
                  </span>
                )}
              </p>
            </div>
          </li>
        );
      })}
    </ul>
  );
}

export function FlagCounts({ red, green, unknown }: { red: number; green: number; unknown: number }) {
  return (
    <span className="tabular whitespace-nowrap text-sm">
      <span className="text-red" title="Red flags">✕ {red}</span>{" "}
      <span className="text-green" title="Green flags">✓ {green}</span>{" "}
      <span className="text-grey" title="Unknown">? {unknown}</span>
      <span className="sr-only">
        {red} red flags, {green} green flags, {unknown} unknown
      </span>
    </span>
  );
}

export function Card({ title, id, children, aside }: { title: string; id?: string; children: React.ReactNode; aside?: React.ReactNode }) {
  return (
    <section id={id} aria-labelledby={id ? `${id}-h` : undefined} className="rounded-xl border border-border bg-surface p-4">
      <div className="mb-3 flex items-baseline justify-between gap-2">
        <h2 id={id ? `${id}-h` : undefined} className="text-base font-semibold">
          {title}
        </h2>
        {aside}
      </div>
      {children}
    </section>
  );
}

export function ProjectLink({ slug, name }: { slug: string; name: string }) {
  return (
    <Link href={`/p/${slug}`} className="font-medium text-text no-underline hover:text-accent">
      {name}
    </Link>
  );
}
