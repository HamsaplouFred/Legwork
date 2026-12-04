import { json, num, query, ts } from "@/lib/db";

/** Untracked projects people keep posting about on X (built by collectors/leads.py). */
export type LeadPost = { url: string; author: string; followers: number | null; topic: string | null; note: string; posted_at: string };
export type Lead = {
  key: string;
  label: string;
  names: string[];
  tickers: string[];
  posts: number;
  accounts: number;
  signals: number;
  maxFollowers: number | null;
  topics: Record<string, number>;
  examples: LeadPost[];
  firstSeen: string | null;
  lastSeen: string | null;
  updatedAt: string | null;
};

export const TOPIC_LABEL: Record<string, string> = {
  upcoming_raise: "Upcoming raise",
  live_raise: "Live raise",
  launch: "Launch",
  product: "Product",
  partnership: "Partnership",
  funding: "Funding",
  team: "Team",
  token: "Token",
  governance: "Governance",
  security: "Security",
  scam_claim: "Scam claim",
  price_talk: "Price talk",
  other: "Other",
};

export async function listLeads(limit = 100): Promise<Lead[]> {
  // shortcut: an empty radar until the leads table exists (the first collector run migrates it); drop the catch after deploy
  const rows = await query("SELECT * FROM leads ORDER BY signals DESC, accounts DESC, last_seen DESC LIMIT ?", [limit]).catch(() => []);
  return rows.map((r) => ({
    key: String(r.key),
    label: String(r.label),
    names: json<string[]>(r.names, []),
    tickers: json<string[]>(r.tickers, []),
    posts: num(r.posts) ?? 0,
    accounts: num(r.accounts) ?? 0,
    signals: num(r.signals) ?? 0,
    maxFollowers: num(r.max_followers),
    topics: json<Record<string, number>>(r.topics, {}),
    examples: json<LeadPost[]>(r.examples, []),
    firstSeen: ts(r.first_seen),
    lastSeen: ts(r.last_seen),
    updatedAt: ts(r.updated_at),
  }));
}
