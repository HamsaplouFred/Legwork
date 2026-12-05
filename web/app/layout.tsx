import type { Metadata, Viewport } from "next";
import { Archivo, Chivo, Chivo_Mono } from "next/font/google";
import Link from "next/link";
import { NavLinks } from "@/components/NavLinks";
import "./globals.css";

const sans = Chivo({ subsets: ["latin"], variable: "--font-chivo", display: "swap" });
const mono = Chivo_Mono({ subsets: ["latin"], variable: "--font-chivo-mono", display: "swap" });
const display = Archivo({ subsets: ["latin"], axes: ["wdth"], variable: "--font-archivo", display: "swap" });

const SITE_URL = process.env.SITE_URL || "http://localhost:3000";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: "UpNComing: evidence for onchain startup raises", template: "%s · UpNComing" },
  description:
    "Find onchain startup raises on Solana and check the evidence behind them: team, code, product, token and treasury, with a source for every fact.",
  openGraph: { siteName: "UpNComing", type: "website", images: [{ url: "/og.jpg", width: 1200, height: 750, alt: "A tunnel of 40 Solana startup sites around a gold core" }] },
  twitter: { card: "summary_large_image" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#fff7e8",
};

// Five places in the header; the reference pages (coverage, methodology, about) live in the footer.
const NAV = [
  { href: "/discover", label: "Discover" },
  { href: "/market", label: "Overview" },
  { href: "/changes", label: "What changed" },
  { href: "/people", label: "People" },
  { href: "/watchlist", label: "Watchlist" },
  { href: "/radar", label: "Radar" },
  { href: "/compare", label: "Compare" },
  { href: "/wallet", label: "Check my bag" },
];

const JSON_LD = {
  "@context": "https://schema.org",
  "@graph": [
    { "@type": "WebSite", name: "UpNComing", url: SITE_URL },
    { "@type": "Organization", name: "UpNComing", url: SITE_URL, logo: `${SITE_URL}/brand/dig.svg` },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${sans.variable} ${mono.variable} ${display.variable}`}>
      <body className="min-h-screen">
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(JSON_LD) }} />
        <a href="#main" className="skip-link">
          Skip to content
        </a>
        <header className="site-header">
          <div className="site-frame site-header-row">
            <Link href="/" className="wordmark no-underline" aria-label="UpNComing, back to the tunnel">
              {/* eslint-disable-next-line @next/next/no-img-element -- static SVG logo; next/image needs a loader on Workers */}
              <img src="/brand/upncoming-horizontal.svg" alt="UpNComing" width={182} height={36} className="wordmark-logo" />
            </Link>
            <nav aria-label="Main">
              <NavLinks items={NAV} />
            </nav>
          </div>
        </header>
        <main id="main" className="site-frame py-10">
          {children}
        </main>
        <footer className="site-footer dark">
          <div className="site-frame">
            <div className="footer-grid">
              <p className="max-w-md">
                <strong className="font-medium text-text">Not financial advice.</strong> We show what can be checked and where it
                came from. Nobody can pay for coverage or wording.
              </p>
              <ul className="footer-links">
                <li><Link href="/coverage" className="nav-link">Coverage</Link></li>
                <li><Link href="/methodology" className="nav-link">Methodology</Link></li>
                <li><Link href="/about" className="nav-link">About</Link></li>
                <li><Link href="/corrections" className="nav-link">Corrections</Link></li>
              </ul>
            </div>
            {/* eslint-disable-next-line @next/next/no-img-element -- decorative SVG wordmark */}
            <img src="/brand/upncoming-wordmark-on-dark.svg" alt="" aria-hidden className="footer-mark" width={1256} height={310} />
            <p className="pb-8 text-xs text-muted">Figure silhouette by Madeleine Price Ball, CC0, via Wikimedia Commons.</p>
          </div>
        </footer>
      </body>
    </html>
  );
}
