"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import shots from "@/public/tiles/manifest.json";
import { DigPop } from "@/components/DigPop";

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

// World units are CSS px. The tunnel is a cylinder along z; its floor (the core) is where the camera lands.
const PER_RING = 8;
const RADIUS = 560;
const GAP = 14;
const TILE_H = 270;
const SPACING = TILE_H + GAP;
const PERSPECTIVE = 560; // must match .tunnel-view
const FLOOR_GAP = 40; // floor sits just under the last ring
const EYE = 150; // eye height above the floor once landed
const STAND = 440; // eye distance from the axis once landed; must stay inside RADIUS
const PITCH = 86; // final camera pitch in degrees (90 = looking level across the floor)
const START = 220; // camera starts this far inside the mouth, so the walls fill the frame
const FLY = 0.58; // scroll share spent flying down the tunnel
const LAND = 0.82; // scroll share at which the camera has landed
const HAS_SHOT = new Set<string>(shots);

const PAGES = [
  { href: "/discover", label: "Discover", note: "Every raise, screen by screen" },
  { href: "/market", label: "Overview", note: "Raised, valued, still building" },
  { href: "/changes", label: "What changed", note: "Facts that moved this week" },
  { href: "/coverage", label: "Coverage", note: "How much we could verify" },
  { href: "/compare", label: "Compare", note: "Two to four side by side" },
  { href: "/wallet", label: "Check my bag", note: "Paste a wallet" },
  { href: "/fund", label: "People's fund", note: "Fees paid back to holders" },
  { href: "/methodology", label: "Methodology", note: "How each check is decided" },
];

const clamp01 = (n: number) => Math.min(1, Math.max(0, n));
const ease = (t: number) => 1 - Math.pow(1 - t, 3);
const easeInOut = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

function month(iso: string | null) {
  return iso ? new Date(iso).toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" }) : "date not recorded";
}

// Rings near the mouth load with the page; deeper rings wait until the page has loaded, so they never hold up the first frame.
const EAGER_RINGS = 4;
// On a phone the nearest ring sits wholly outside the screen (RADIUS is wider than half the viewport) and the camera
// only moves away from it, so its tiles get an empty pixel there instead of a download.
const BLANK = "data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==";

function Tile({ p, ring, show }: { p: TunnelProject; ring: number; show: boolean }) {
  const shot = HAS_SHOT.has(p.slug);
  return (
    <Link href={`/p/${p.slug}`} tabIndex={-1} className="tunnel-tile no-underline" data-pad={p.launchpadSlug}>
      {shot ? (
        show && (
          // 960px WebP (perspective magnifies near rings well past their 426px layout size); 560px on phones. Made by scripts/tile-webp.mjs.
          <picture className="tunnel-pic">
            <source media="(max-width: 640px)" srcSet={ring === 0 ? BLANK : `/tiles/sm/${p.slug}.webp`} />
            <source srcSet={`/tiles/${p.slug}.webp`} type="image/webp" />
            <img src={`/tiles/${p.slug}.jpg`} alt="" width={960} height={600} className="tunnel-shot" decoding="async" fetchPriority={ring < EAGER_RINGS ? "high" : "low"} draggable={false} />
          </picture>
        )
      ) : (
        <span className="tunnel-ticker font-mono">{p.ticker ?? p.name}</span>
      )}
      {p.launchpadSlug !== "independent" && <span className="tunnel-pad-chip">{p.launchpad}</span>}
      <span className="tunnel-label">
        <span className="truncate">{p.name}</span>
        {p.ticker && <span className="tunnel-tick font-mono">${p.ticker}</span>}
      </span>
    </Link>
  );
}

export function Tunnel({ projects }: { projects: TunnelProject[] }) {
  const ref = useRef<HTMLElement>(null);
  const cameraRef = useRef<HTMLDivElement>(null);
  const introRef = useRef<HTMLDivElement>(null);
  const coreRef = useRef<HTMLDivElement>(null);
  const padRef = useRef<HTMLDivElement>(null);
  const figureRef = useRef<HTMLDivElement>(null);
  const depthRef = useRef<HTMLParagraphElement>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const [deepReady, setDeepReady] = useState(false);
  const total = projects.length;
  const rings = Math.ceil(total / PER_RING);
  const floor = -((rings - 1) * SPACING + TILE_H / 2 + FLOOR_GAP);
  const travel = (rings - 2.6) * SPACING + PERSPECTIVE; // eye stops two rings short of the core, so the tunnel still frames it

  useEffect(() => {
    const go = () => setDeepReady(true);
    if (document.readyState === "complete") {
      go();
      return;
    }
    window.addEventListener("load", go, { once: true });
    window.addEventListener("scroll", go, { once: true, passive: true });
    return () => {
      window.removeEventListener("load", go);
      window.removeEventListener("scroll", go);
    };
  }, []);

  useEffect(() => {
    const el = ref.current;
    const camera = cameraRef.current;
    const intro = introRef.current;
    const core = coreRef.current;
    const pad = padRef.current;
    const figure = figureRef.current;
    const depth = depthRef.current;
    const end = endRef.current;
    if (!el || !camera || !intro || !core || !pad || !figure || !depth || !end) return;
    let frame = 0;
    let lastRing = -1;
    let open: boolean | null = null;

    // Only transform and opacity change, on a handful of elements, so scrolling never restyles the tiles.
    const update = () => {
      frame = 0;
      const r = el.getBoundingClientRect();
      const p = clamp01(-r.top / (r.height - window.innerHeight));
      const fly = clamp01(p / FLY); // linear, so the camera keeps moving into the landing
      const land = easeInOut(clamp01((p - FLY) / (LAND - FLY)));
      const after = ease(clamp01((p - LAND + 0.04) / (1 - LAND)));

      // Camera point P (the eye sits PERSPECTIVE behind it). Fly: straight down the axis.
      // Land: pitch up to look across the floor while P drops to eye height and backs toward the wall.
      const py = lerp(0, STAND - PERSPECTIVE, land);
      const pz = lerp(-lerp(START, travel, fly), floor + EYE, land);
      camera.style.transform = `rotateX(${land * PITCH}deg) translate3d(0, ${-py}px, ${-pz}px)`;

      intro.style.opacity = String(clamp01(1 - p * 5));
      intro.style.visibility = p > 0.2 ? "hidden" : "visible";
      core.style.opacity = String(1 - land);
      pad.style.opacity = String(land);
      figure.style.opacity = String(clamp01(land * 2.5 - 1.2));
      figure.toggleAttribute("data-up", land > 0.82); // Dig pops out once the camera has nearly landed
      depth.style.opacity = String(clamp01(p * 10) * (1 - land));
      end.style.opacity = String(after);
      end.style.transform = `translateY(${(1 - after) * 24}px)`;
      const nowOpen = after > 0.6;
      if (nowOpen !== open) end.toggleAttribute("inert", !(open = nowOpen));

      const ring = Math.min(rings - 1, Math.max(0, Math.floor((lerp(START, travel, fly) - PERSPECTIVE) / SPACING + 1)));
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
  }, [projects, rings, total, travel, floor]);

  if (total === 0) return null;
  const tileW = Math.round((2 * Math.PI * RADIUS) / PER_RING) - GAP;

  return (
    <section ref={ref} className="tunnel" aria-labelledby="tunnel-h">
      <div className="tunnel-stage">
        <div className="tunnel-view">
          <div ref={cameraRef} className="tunnel-camera">
            {/* Floor: the cobalt core seen down the tunnel, then a small pool of light under Dig's hole. */}
            <div ref={coreRef} className="tunnel-core" style={{ transform: `translateZ(${floor}px)` }} />
            <div ref={padRef} className="tunnel-pad" style={{ transform: `translateZ(${floor + 1}px)` }} />
            <div ref={figureRef} className="tunnel-figure" style={{ transform: `translate3d(0, 0, ${floor}px) rotateX(-90deg)` }}>
              <DigPop />
            </div>

            {/* Captions live in the tunnel, so they fly past with it. Scaled so the first one starts at screen size. */}
            <div ref={introRef} className="tunnel-plane" style={{ transform: `translateZ(${140 - START}px) scale(${(PERSPECTIVE - 140) / PERSPECTIVE})` }}>
              <div className="tunnel-intro">
                <h1 id="tunnel-h" className="text-[clamp(2.75rem,min(7vw,10vh),5rem)] leading-[0.95] tracking-[-0.03em] text-text">
                  Every screen is a real raise.
                </h1>
                <p className="max-w-sm text-muted">
                  {total} Solana startups, each one its own site. Scroll to fly through them.
                </p>
              </div>
            </div>
            <p className="tunnel-plaque" style={{ transform: `translate3d(min(250px, calc(50vw - 15rem)), min(-40px, calc(60vw - 460px)), ${-1 * SPACING}px)` }}>
              Depth is time. The newest raises sit at the mouth, the oldest by the core.
            </p>
            <p className="tunnel-plaque" style={{ transform: `translate3d(max(-470px, calc(1rem - 50vw)), max(60px, calc(460px - 75vw)), ${-1.9 * SPACING}px)` }}>
              <span className="if-hover">Hover a screen to stop its ring. Click it to see the evidence.</span>
              <span className="if-touch">Tap any screen to see the evidence behind it.</span>
            </p>

            <div aria-hidden>
              {Array.from({ length: rings }, (_, r) => (
                <div key={r} className="tunnel-ring" style={{ transform: `translateZ(${-r * SPACING}px)` }}>
                  <div
                    className={r % 2 ? "tunnel-spin tunnel-spin-rev" : "tunnel-spin"}
                    style={{ animationDuration: `${90 + r * 15}s`, "--fog": (1 - r * 0.08).toFixed(2) } as React.CSSProperties}
                  >
                    {projects.slice(r * PER_RING, (r + 1) * PER_RING).map((p, i) => (
                      <div
                        key={p.slug}
                        className="tunnel-slot"
                        style={{
                          width: tileW,
                          height: TILE_H,
                          transform: `rotateZ(${(360 / PER_RING) * i + (r % 2) * (180 / PER_RING)}deg) translateY(${-RADIUS}px) rotateX(-90deg)`,
                        }}
                      >
                        <Tile p={p} ring={r} show={r < EAGER_RINGS || deepReady} />
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <p ref={depthRef} className="tunnel-depth font-mono text-sm text-accent tabular" />

        <div ref={endRef} className="tunnel-end" inert>
          <h2 className="leading-[1.05] tracking-[-0.03em] text-text">
            That was all {total}. <em>Dig into the evidence.</em>
          </h2>
          <nav aria-label="Explore UpNComing">
            <ul className="tunnel-dock">
              {PAGES.map((pg) => (
                <li key={pg.href}>
                  <Link href={pg.href} className="tunnel-dock-link no-underline">
                    <span className="font-semibold text-text">
                      {pg.label} <span className="tunnel-dock-arrow">→</span>
                    </span>
                    <span className="text-sm text-muted">{pg.note}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        </div>
      </div>
    </section>
  );
}
