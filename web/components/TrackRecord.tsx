import Link from "next/link";
import { date } from "@/lib/format";
import type { PersonProject } from "@/lib/people";

const STATUS: Record<string, string> = { active: "Active", inactive: "Inactive", liquidated: "Liquidated" };

/** The raises a person is listed on, newest first. Flag counts are evidence counts, not a verdict. */
export function TrackRecord({ projects, exclude }: { projects: PersonProject[]; exclude?: string }) {
  const shown = projects.filter((p) => p.slug !== exclude);
  return (
    <ul className="space-y-1 text-sm">
      {shown.map((p) => (
        <li key={p.slug}>
          {p.status === "active" ? (
            <Link href={`/p/${p.slug}`} className="project-link">
              {p.name}
            </Link>
          ) : (
            <span className="font-medium">{p.name}</span>
          )}
          <span className="text-muted">
            {" "}
            · {p.role} · {STATUS[p.status] ?? p.status} · launched {date(p.launchDate)} ·{" "}
            {p.red === null ? "flags not computed" : `✕ ${p.red} red, ✓ ${p.green} green`}
          </span>
        </li>
      ))}
    </ul>
  );
}
