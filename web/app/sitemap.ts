import type { MetadataRoute } from "next";
import { query } from "@/lib/db";

export const revalidate = 3600;

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const base = process.env.SITE_URL || "http://localhost:3000";
  const projects = await query<{ slug: string }>("SELECT slug FROM projects WHERE status = 'active' ORDER BY slug");
  return [
    ...["", "/discover", "/people", "/compare", "/wallet", "/methodology", "/about", "/fund", "/corrections"].map((p) => ({ url: `${base}${p}` })),
    ...projects.map((p) => ({ url: `${base}/p/${p.slug}`, changeFrequency: "daily" as const })),
  ];
}
