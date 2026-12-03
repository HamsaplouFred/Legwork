/** Types shared by server pages and client components (no server-only imports here). */

export const CATEGORIES = ["traction", "build", "runway", "market", "safety"] as const;
export type Category = (typeof CATEGORIES)[number];

export type EvidenceItem = {
  id: number;
  key: string;
  kind: "claim" | "check";
  category: string;
  value: Record<string, unknown>;
  sourceUrl: string;
  fetchedAt: string | null;
  lastCheckedAt: string | null;
  collector: string;
};

export type FlagRow = {
  ruleId: string;
  color: "red" | "green" | "info";
  triggered: boolean | null;
  detail: string;
  evidenceIds: number[];
};

export type Coverage = {
  scores: Record<Category, number | null>; // null = unknown, never 0
  reasons: Partial<Record<Category, string>>;
  evidenceIds: Partial<Record<Category, number[]>>;
  total: number;
  computedAt: string | null;
};

export type Sourced<T> = { value: T; sourceUrl: string | null; checkedAt: string | null; note?: string };

export type ProjectSummaryRow = {
  id: number;
  slug: string;
  name: string;
  ticker: string | null;
  launchpad: string;
  launchpadSlug: string;
  category: string;
  launchDate: string | null;
  coverage: Coverage | null;
  red: number;
  green: number;
  unknown: number;
  liquidity: Sourced<number | null>;
  noPool: boolean;
  runway: Sourced<number | null> & { companyReported: boolean };
  lastPush: Sourced<string | null>;
  hasPublicCode: boolean;
  raiseDate: string | null;
  raisingNow: boolean;
  lastChecked: string | null;
};

