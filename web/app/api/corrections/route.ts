import { NextResponse } from "next/server";
import { insertCorrection, query } from "@/lib/db";

export async function POST(request: Request): Promise<NextResponse> {
  const form = await request.formData();
  const back = (q: string) => NextResponse.redirect(new URL(`/corrections?${q}`, request.url), 303);
  if (String(form.get("website") ?? "")) return back("sent=1"); // spam trap: pretend success
  const contact = String(form.get("contact") ?? "").trim().slice(0, 200);
  const message = String(form.get("message") ?? "").trim().slice(0, 2000);
  if (!contact || message.length < 10) return back("error=1");
  const slug = String(form.get("project") ?? "");
  let projectId: number | null = null;
  if (slug) {
    const rows = await query<{ id: number }>("SELECT id FROM projects WHERE slug = ?", [slug]);
    projectId = rows[0] ? Number(rows[0].id) : null;
  }
  await insertCorrection(projectId, contact, message);
  return back("sent=1");
}
