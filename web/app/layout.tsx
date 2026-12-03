import type { Metadata, Viewport } from "next";
import Link from "next/link";
import "./globals.css";

const SITE_URL = process.env.SITE_URL || "http://localhost:3000";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: "LegWork: evidence for onchain startup raises", template: "%s · LegWork" },
  description:
    "Find onchain startup raises on Solana and check the evidence behind them: team, code, product, token and treasury, with a source for every fact.",
  openGraph: { siteName: "LegWork", type: "website" },
  twitter: { card: "summary" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: [
    { media: "(prefers-color-scheme: dark)", color: "#0b0d10" },
    { media: "(prefers-color-scheme: light)", color: "#fbfbfa" },
  ],
};

const NAV = [
  { href: "/", label: "Discover" },
  { href: "/market", label: "Overview" },
  { href: "/changes", label: "What changed" },
  { href: "/coverage", label: "Coverage" },
  { href: "/compare", label: "Compare" },
  { href: "/wallet", label: "Check my bag" },
  { href: "/methodology", label: "Methodology" },
  { href: "/about", label: "About" },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen">
        <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:bg-surface focus:p-2">
          Skip to content
        </a>
        <header className="border-b border-border">
          <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
            <Link href="/" className="text-lg font-semibold text-text no-underline">
              LegWork
            </Link>
            <nav aria-label="Main">
              <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
                {NAV.map((n) => (
                  <li key={n.href}>
                    <Link href={n.href} className="text-muted no-underline hover:text-text">
                      {n.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          </div>
        </header>
        <main id="main" className="mx-auto max-w-6xl px-4 py-6">
          {children}
        </main>
        <footer className="mt-12 border-t border-border">
          <div className="mx-auto max-w-6xl space-y-2 px-4 py-6 text-sm text-muted">
            <p>
              <strong className="text-text">Not financial advice.</strong> LegWork shows what can be verified about a
              project and where it came from. It never says what to buy or sell. Do your own research.
            </p>
            <p>
              Projects and launchpads cannot pay for coverage, rankings or wording.{" "}
              <Link href="/about">How we stay independent</Link> · <Link href="/corrections">Request a correction</Link> ·{" "}
              <Link href="/methodology">Methodology</Link>
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
