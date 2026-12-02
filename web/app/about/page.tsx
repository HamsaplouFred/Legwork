import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "About",
  description: "Receipts is an independent evidence layer for onchain startup raises. Projects and launchpads cannot pay for coverage or rankings.",
};

export default function AboutPage() {
  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-semibold">About Receipts</h1>
      <p>
        Investors commit millions to onchain startup raises with little more than a social feed to go on. Receipts collects the
        evidence that exists (team, code, product, token, treasury) across every Solana launchpad, and shows it with a source
        for every fact, before you buy and after.
      </p>

      <section aria-labelledby="independence" className="space-y-2 rounded-xl border border-border bg-surface p-4">
        <h2 id="independence" className="text-lg font-semibold">
          Independence
        </h2>
        <ul className="list-disc space-y-1 pl-5">
          <li>
            Projects and launchpads <strong>cannot pay</strong> for coverage, rankings, badges, placement or wording.
          </li>
          <li>
            Businesses that use our data (embeds, API, screening) pay for access and integration, never for how anything is
            scored or shown.
          </li>
          <li>
            A launchpad that embeds Receipts sees the same evidence everyone else sees, including the red flags on its own
            projects.
          </li>
          <li>Scores measure how much verifiable evidence exists, never whether to buy.</li>
        </ul>
      </section>

      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Privacy</h2>
        <ul className="list-disc space-y-1 pl-5">
          <li>
            For founders, we record only public, professional information tied to their role in the project, and only through
            links they or the project published. We never try to identify pseudonymous founders.
          </li>
          <li>The wallet check is read-only, and we don&apos;t store the address.</li>
          <li>Your watchlist lives only in your browser. There are no tracking pixels or ad networks.</li>
        </ul>
      </section>

      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Launchpad data</h2>
        <p>
          MetaDAO&apos;s and Star&apos;s terms of service don&apos;t allow automated access to their sites, so we don&apos;t scrape
          them. Live and upcoming raises will appear once a launchpad gives us permission or an official feed. Until then we
          rely on onchain data, DexScreener and other public sources.
        </p>
      </section>

      <p>
        <Link href="/methodology">How we collect and score evidence</Link> · <Link href="/corrections">Request a correction</Link>
      </p>
      <p className="text-sm text-muted">Not financial advice.</p>
    </div>
  );
}
