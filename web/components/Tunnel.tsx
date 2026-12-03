"use client";

import Link from "next/link";
import { useEffect, useRef } from "react";
import shots from "@/public/tiles/manifest.json";

export type TunnelProject = {
  slug: string;
  name: string;
  ticker: string | null;
  launchpad: string;
  launchpadSlug: string;
  category: string;
  raiseDate: string | null;
  red: number;
  green: number;
  unknown: number;
};

const PER_RING = 7;
const RADIUS = 560; // px
const SPACING = 380; // px between rings
const GAP = 16; // px between tiles
const FLY = 0.72; // share of the scroll spent flying in; the rest turns the camera to reveal the index
const HAS_SHOT = new Set<string>(shots);

const PAGES = [
  { href: "#projects-h", label: "All projects", note: "Sort and filter every raise by evidence, flags and date" },
  { href: "/market", label: "Overview", note: "The whole market at once: raised, valued, still building" },
  { href: "/changes", label: "What changed", note: "Every fact that moved since you last looked" },
  { href: "/coverage", label: "Coverage", note: "How much we could verify, project by project" },
  { href: "/compare", label: "Compare", note: "Two to four projects side by side" },
  { href: "/wallet", label: "Check my bag", note: "Paste a wallet, see the evidence behind what it holds" },
  { href: "/methodology", label: "Methodology", note: "How every check and flag is decided" },
];

const clamp01 = (n: number) => Math.min(1, Math.max(0, n));
const ease = (t: number) => 1 - Math.pow(1 - t, 3);

function month(iso: string | null) {
  return iso ? new Date(iso).toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" }) : "date not recorded";
}

function Tile({ p }: { p: TunnelProject }) {
  const shot = HAS_SHOT.has(p.slug);
  return (
    <Link href={`/p/${p.slug}`} tabIndex={-1} className="tunnel-tile no-underline" data-pad={p.launchpadSlug} data-shot={shot || undefined}>
      {shot ? (
        // eslint-disable-next-line @next/next/no-img-element -- 40 small static jpgs on 3D faces; next/image adds wrappers that break the 3D layout
        <img src={`/tiles/${p.slug}.jpg`} alt="" className="tunnel-shot" decoding="async" draggable={false} />
      ) : (
        <span className="tunnel-ticker font-mono">{p.ticker ?? p.name}</span>
      )}
      <span className="tunnel-label">
        <span className="flex items-baseline justify-between gap-3">
          <span className="font-serif text-3xl leading-none">{p.name}</span>
          {p.ticker && <span className="font-mono text-sm font-bold text-[var(--core)]">${p.ticker}</span>}
        </span>
        <span className="flex justify-between gap-3 text-xs">
          <span>
            {p.launchpad} · {p.category}
          </span>
          <span className="flex gap-3 font-mono font-semibold">
            <span className="text-[var(--red-on-label)]">✕ {p.red} red</span>
            <span className="text-[var(--green-on-label)]">✓ {p.green} green</span>
            <span className="text-[var(--grey-on-label)]">? {p.unknown} unknown</span>
          </span>
        </span>
      </span>
    </Link>
  );
}

export function Tunnel({ projects }: { projects: TunnelProject[] }) {
  const ref = useRef<HTMLElement>(null);
  const cameraRef = useRef<HTMLDivElement>(null);
  const captionRef = useRef<HTMLDivElement>(null);
  const depthRef = useRef<HTMLParagraphElement>(null);
  const indexRef = useRef<HTMLElement>(null);
  const total = projects.length;
  const rings = Math.ceil(total / PER_RING);
  const travel = Math.max(0, rings - 0.6) * SPACING;

  useEffect(() => {
    const el = ref.current;
    const camera = cameraRef.current;
    const caption = captionRef.current;
    const depth = depthRef.current;
    const index = indexRef.current;
    if (!el || !camera || !caption || !depth || !index) return;
    let frame = 0;
    let lastRing = -1;
    let open: boolean | null = null;

    // Writes only transform and opacity on four elements, so scrolling never restyles the tiles.
    const update = () => {
      frame = 0;
      const r = el.getBoundingClientRect();
      const p = clamp01(-r.top / (r.height - window.innerHeight));
      const fly = ease(clamp01(p / FLY));
      const turn = ease(clamp01((p - FLY) / (1 - FLY)));

      // At the core the camera slides left and turns slightly, so the core moves right and leaves the left side empty for the index.
      const z = fly * travel - turn * SPACING * 0.3;
      camera.style.transform = `translate3d(${turn * 38}vw, 0, 0) rotateY(${turn * 14}deg) translateZ(${z}px)`;

      caption.style.opacity = String(clamp01(1 - p * 4));
      caption.style.transform = `translateY(${-Math.max(0, r.top)}px)`; // keep it above the fold until the stage sticks
      depth.style.opacity = String(clamp01(p * 8) * (1 - turn));
      index.style.opacity = String(turn);
      index.style.transform = `translateX(${(1 - turn) * -40}px)`;
      const nowOpen = turn > 0.6;
      if (nowOpen !== open) index.toggleAttribute("inert", !(open = nowOpen));

      const ring = Math.min(rings - 1, Math.floor((fly * travel) / SPACING + 0.3));
      const first = projects[ring * PER_RING];
      if (ring !== lastRing && first) {
        lastRing = ring;
        depth.textContent = `${month(first.raiseDate)} · ${Math.min(total, (ring + 1) * PER_RING)} of ${total} raises`;
      }
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      cancelAnimationFrame(frame);
    };
  }, [projects, rings, total, travel]);

  if (total === 0) return null;
  const tileW = Math.round((2 * Math.PI * RADIUS) / PER_RING) - GAP;

  return (
    <section ref={ref} className="tunnel" aria-labelledby="tunnel-h">
      <div className="tunnel-stage">
        <div className="tunnel-view" aria-hidden>
          <div ref={cameraRef} className="tunnel-camera">
            <div className="tunnel-core" style={{ transform: `translateZ(${-(rings + 0.4) * SPACING}px)` }} />
            {Array.from({ length: rings }, (_, r) => (
              <div key={r} className="tunnel-ring" style={{ transform: `translateZ(${-r * SPACING}px)` }}>
                <div
                  className={r % 2 ? "tunnel-spin tunnel-spin-rev" : "tunnel-spin"}
                  style={{ animationDuration: `${70 + r * 12}s`, "--fog": (1 - r * 0.1).toFixed(2) } as React.CSSProperties}
                >
                  {projects.slice(r * PER_RING, (r + 1) * PER_RING).map((p, i) => (
                    <div
                      key={p.slug}
                      className="tunnel-slot"
                      style={{
                        width: tileW,
                        height: SPACING - GAP,
                        transform: `rotateZ(${(360 / PER_RING) * i + (r % 2) * (180 / PER_RING)}deg) translateY(${-RADIUS}px) rotateX(-90deg)`,
                      }}
                    >
                      <Tile p={p} />
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div ref={captionRef} className="tunnel-caption">
          <h1 id="tunnel-h" className="font-serif text-[clamp(2.5rem,min(7vw,9vh),4.5rem)] leading-[1.05] text-text">
            Every tile is a real raise.
          </h1>
          <p className="max-w-md text-muted">
            {total} Solana startup raises, newest at the mouth and older the deeper you go. Scroll to fly through them, or click
            any tile to see what can be verified about it.
          </p>
        </div>
        <p ref={depthRef} className="tunnel-depth font-mono text-sm text-accent tabular" />

        <nav ref={indexRef} className="tunnel-index" aria-label="Explore LegWork" inert>
          <h2 className="font-serif text-[clamp(2rem,4vw,3.25rem)] leading-[1.05] text-text">
            That was all {total}. Now check the evidence.
          </h2>
          <ul className="mt-8 divide-y divide-border border-y border-border">
            {PAGES.map((pg) => (
              <li key={pg.href}>
                <Link href={pg.href} className="tunnel-index-link no-underline">
                  <span className="text-lg font-semibold text-text">{pg.label}</span>
                  <span className="text-sm text-muted">{pg.note}</span>
                  <span aria-hidden className="tunnel-index-arrow">
                    →
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </div>
    </section>
  );
}
