// Captures each project's own site for Discover: 1440px wide at 2x, the top 1800px of the page, plus the
// site's own one-line description (shown on Discover as a claim, in their words).
// Usage (playwright must resolve from the working directory):
//   node web/scripts/capture-sites.mjs <projects.json> <out dir>
// projects.json: [{ slug, name, website, launchpad }]. A site that fails to load falls back to its launchpad page.
import { createRequire } from "node:module";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";

const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");

const [listPath, outDir] = process.argv.slice(2);
if (!listPath || !outDir) throw new Error("usage: capture-sites.mjs <projects.json> <out dir>");
const projects = JSON.parse(await readFile(listPath, "utf8"));
await mkdir(outDir, { recursive: true });

const W = 1440;
const H = 1800;

async function capture(page, url) {
  const res = await page.goto(url, { waitUntil: "load", timeout: 30000 });
  if (!res || res.status() >= 400) throw new Error(`HTTP ${res ? res.status() : "none"}`);
  await page.waitForTimeout(3000);
  // Close cookie banners the privacy-preserving way when a button says so.
  const decline = page.getByRole("button", { name: /reject|decline|necessary only|deny/i }).first();
  if (await decline.isVisible().catch(() => false)) await decline.click({ timeout: 2000 }).catch(() => {});
  await page.waitForTimeout(500);
  const meta = await page.evaluate(() => {
    const pick = (sel) => document.querySelector(sel)?.getAttribute("content")?.trim() || null;
    return {
      description: pick('meta[name="description"]') || pick('meta[property="og:description"]') || pick('meta[name="twitter:description"]'),
      height: document.documentElement.scrollHeight,
    };
  });
  const height = Math.max(900, Math.min(H, meta.height));
  return { description: meta.description, height };
}

const browser = await chromium.launch();
const out = [];
for (const p of projects) {
  const ctx = await browser.newContext({ viewport: { width: W, height: 900 }, deviceScaleFactor: 2, locale: "en-US" });
  const page = await ctx.newPage();
  let source = "site";
  let info = null;
  for (const [kind, url] of [["site", p.website], ["launchpad", p.launchpad]]) {
    if (!url) continue;
    try {
      info = await capture(page, url);
      source = kind;
      break;
    } catch (e) {
      console.error(`${p.slug}: ${kind} failed (${e.message})`);
    }
  }
  if (info) {
    await page.screenshot({ path: path.join(outDir, `${p.slug}.jpg`), type: "jpeg", quality: 80, clip: { x: 0, y: 0, width: W, height: info.height }, fullPage: true });
    const description = info.description ? info.description.replace(/\s+/g, " ").slice(0, 240) : null;
    out.push({ slug: p.slug, source, url: source === "site" ? p.website : p.launchpad, description, height: info.height, capturedAt: new Date().toISOString() });
    console.log(`${p.slug}: ${source}, ${info.height}px, ${description ? "description" : "no description"}`);
  } else {
    console.log(`${p.slug}: no capture`);
  }
  await ctx.close();
}
await browser.close();
await writeFile(path.join(outDir, "sites.json"), JSON.stringify(out, null, 2));
