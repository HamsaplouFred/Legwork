import type { Metadata, Viewport } from "next";
import { Instrument_Sans, Instrument_Serif, JetBrains_Mono } from "next/font/google";
import Link from "next/link";
import { NavLinks } from "@/components/NavLinks";
import "./globals.css";

const sans = Instrument_Sans({ subsets: ["latin"], variable: "--font-instrument-sans", display: "swap" });
const serif = Instrument_Serif({ subsets: ["latin"], weight: "400", variable: "--font-instrument-serif", display: "swap" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-jetbrains-mono", display: "swap" });

const SITE_URL = process.env.SITE_URL || "http://localhost:3000";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: "UpNComing: evidence for onchain startup raises", template: "%s · UpNComing" },
  description:
    "Find onchain startup raises on Solana and check the evidence behind them: team, code, product, token and treasury, with a source for every fact.",
  openGraph: { siteName: "UpNComing", type: "website" },
  twitter: { card: "summary" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#070a1f",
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
    <html lang="en" className={`${sans.variable} ${serif.variable} ${mono.variable}`}>
      <body className="min-h-screen">
        <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:bg-surface focus:p-2">
          Skip to content
        </a>
        <header className="border-b border-border">
          <div className="mx-auto flex max-w-6xl flex-wrap items-baseline gap-x-10 gap-y-2 px-4 py-4">
            <Link href="/" className="font-serif text-2xl text-text no-underline">
              UpNComing
            </Link>
            <nav aria-label="Main">
              <NavLinks items={NAV} />
            </nav>
          </div>
        </header>
        <main id="main" className="mx-auto max-w-6xl px-4 py-6">
          {children}
        </main>
        <footer className="mt-12 border-t border-border">
          <div className="mx-auto max-w-6xl space-y-2 px-4 py-6 text-sm text-muted">
            <p>
              <strong className="text-text">Not financial advice.</strong> UpNComing shows what can be verified about a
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
