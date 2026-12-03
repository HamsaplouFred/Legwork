import type { Metadata } from "next";
import Link from "next/link";
import { RULES, RULE_ORDER, METHODOLOGY_VERSION, METHODOLOGY_DATE } from "@/lib/rules";

export const metadata: Metadata = {
  title: "Methodology",
  description: "How LegWork collects evidence, separates claims from checks, scores evidence coverage and raises flags.",
};

const BARS = [
  ["Traction", "An independent source reports usage or revenue (DefiLlama TVL or revenue, a credible third-party report)", "Company-reported usage only, or weak signals", "Checked and nothing found (? when not checked)"],
  ["Build", "3+ public non-fork repos pushed in the last 30 days, or verified shipping (an App Store listing, a GitHub release in the last 180 days)", "Some public code or shipping evidence, older or thin", "None found"],
  ["Runway", "18 months or more (labelled company-reported where it is)", "9 to 18 months", "Under 9 months (unknown shows as ?, not 0)"],
  ["Market", "Liquidity of $250K or more and 1,000+ holders", "One of the two", "Neither (? when neither was checked)"],
  ["Safety", "Freeze authority off; mint authority off or held by a labelled treasury or multisig; no incident", "Unlabelled mint authority, or an incident resolved with reimbursement", "Active freeze authority or an unresolved incident (? when not checked)"],
] as const;

export default function MethodologyPage() {
  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold">Methodology</h1>
      <p className="text-sm text-muted">
        Version {METHODOLOGY_VERSION}, {METHODOLOGY_DATE}. Changes in this version: notes (grey) separated from flags;
        &quot;No market yet&quot; is now a note; &quot;Trades below raise&quot; now compares against the raise price per token;
        new note &quot;Valued below its treasury&quot;; unknown bars show as ?, not 0; the list is sorted by raise date.
      </p>

      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Evidence, not advice</h2>
        <p>
          LegWork collects public evidence about each project and shows it with its source and the time it was checked. We
          never say whether to buy or sell, and we never estimate a number we couldn&apos;t source: it shows as{" "}
          <em>Unknown</em>.
        </p>
        <p>
          Every item is either a <strong>check</strong> (something we verified from a source, such as onchain data, GitHub or
          DexScreener) or a <strong>claim</strong> (something the team or launchpad says, such as a company-reported runway).
          Claims are always labelled.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Where the evidence comes from</h2>
        <ul className="list-disc space-y-1 pl-5">
          <li>Code: GitHub&apos;s public API for repos the project or its website links to.</li>
          <li>Token: Solana mint accounts and top holders (labelled pools, treasuries and program accounts are separated from wallets).</li>
          <li>Market: DexScreener. &quot;No pool found&quot; is recorded too.</li>
          <li>Usage: DefiLlama TVL and revenue, and Apple App Store listings.</li>
          <li>Treasury and governance: onchain balances of labelled treasury accounts, and editor-entered decisions with a source link.</li>
          <li>The project&apos;s own website: whether it&apos;s up, and which code and app links it publishes.</li>
        </ul>
        <p className="text-sm text-muted">
          We don&apos;t scrape sites whose terms forbid automated access. Today that includes MetaDAO and Star themselves.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Evidence coverage bars</h2>
        <p>
          Each project gets five bars from 0 to 2. They measure <strong>how much verifiable evidence exists</strong>, not
          whether the project is good. A bar we haven&apos;t checked shows as <strong>?</strong> with a dashed outline, never
          as 0. The list is sorted by raise date, not by these bars.
        </p>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-muted">
              <tr>
                <th scope="col" className="py-1 pr-3">Bar</th>
                <th scope="col" className="py-1 pr-3">2</th>
                <th scope="col" className="py-1 pr-3">1</th>
                <th scope="col" className="py-1">0</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border align-top">
              {BARS.map(([name, two, one, zero]) => (
                <tr key={name}>
                  <th scope="row" className="py-2 pr-3 font-medium">{name}</th>
                  <td className="py-2 pr-3">{two}</td>
                  <td className="py-2 pr-3">{one}</td>
                  <td className="py-2">{zero}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-sm text-muted">
          A project is never marked down because its business doesn&apos;t publish code: verified shipping counts for Build.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Flags</h2>
        <p>
          Each flag is <strong>triggered</strong>, <strong>checked and not found</strong>, or <strong>Unknown</strong> (not
          enough evidence to decide). Unknown is never shown as passing.
        </p>
        <div className="grid gap-4 sm:grid-cols-3">
          {(["red", "green", "info"] as const).map((color) => (
            <div key={color}>
              <h3 className={`mb-1 text-sm font-semibold ${color === "red" ? "text-red" : color === "green" ? "text-green" : "text-muted"}`}>
                {color === "red" ? "Red flags" : color === "green" ? "Green flags" : "Notes (never counted as flags)"}
              </h3>
              <ul className="list-disc pl-5 text-sm">
                {RULE_ORDER.filter((id) => RULES[id]?.color === color).map((id) => (
                  <li key={id}>{RULES[id]?.title}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </section>

      <section className="space-y-2">
        <h2 className="text-lg font-semibold">AI summaries</h2>
        <p>
          The summary on a project page is written by AI from that project&apos;s evidence only. Every sentence cites the evidence
          it rests on, and the summary is checked in code before it&apos;s shown: real citations, claims kept separate from checks,
          and no advice or speculation. It&apos;s rewritten only when the evidence changes.
        </p>
      </section>

      <p>
        Found a mistake? <Link href="/corrections">Request a correction</Link>.
      </p>
    </div>
  );
}
