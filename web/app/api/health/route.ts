import { NextResponse } from "next/server";
import { query, ts } from "@/lib/db";

// Always live: uptime monitors and the deploy check read this.
export const dynamic = "force-dynamic";

const MAX_AGE_HOURS = 48;

export async function GET(): Promise<NextResponse> {
  try {
    const [row] = await query<{ newest: unknown; projects: unknown }>(
      "SELECT (SELECT MAX(last_checked_at) FROM evidence) AS newest, (SELECT COUNT(*) FROM projects WHERE status = 'active') AS projects",
    );
    const newest = ts(row?.newest);
    const ageHours = newest ? (Date.now() - new Date(newest).getTime()) / 3_600_000 : null;
    const fresh = ageHours !== null && ageHours <= MAX_AGE_HOURS;
    const body = {
      status: fresh ? "ok" : "stale",
      database: "ok",
      projects: Number(row?.projects ?? 0),
      newest_evidence: newest,
      age_hours: ageHours === null ? null : Math.round(ageHours * 10) / 10,
      max_age_hours: MAX_AGE_HOURS,
    };
    return NextResponse.json(body, { status: fresh ? 200 : 503, headers: { "cache-control": "no-store" } });
  } catch {
    return NextResponse.json({ status: "error", database: "unreachable" }, { status: 503, headers: { "cache-control": "no-store" } });
  }
}
