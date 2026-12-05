"use client";

import Link from "next/link";
import { useState } from "react";

// Jupiter's embeddable swap (developers.jup.ag/docs/tool-kits/plugin). The swap runs from the
// visitor's own wallet; our referral fee pays for the site and the people's fund (SPEC.md §1).
const PLUGIN = "https://plugin.jup.ag/plugin-v1.js";
const SOL = "So11111111111111111111111111111111111111112";
const REFERRAL = process.env.NEXT_PUBLIC_JUP_REFERRAL_ACCOUNT ?? "";
// Jupiter accepts 50–255 bps and keeps 20% of it.
const FEE_BPS = Math.min(255, Math.max(50, Number(process.env.NEXT_PUBLIC_JUP_REFERRAL_FEE_BPS ?? 100) || 100));

declare global {
  interface Window {
    Jupiter?: { init: (options: Record<string, unknown>) => void };
  }
}

function loadPlugin(): Promise<void> {
  if (window.Jupiter) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = PLUGIN;
    s.async = true;
    s.onload = () => resolve();
    s.onerror = () => reject(new Error("Jupiter swap failed to load"));
    document.head.appendChild(s);
  });
}

const jupiterUrl = (mint: string) => `https://jup.ag/swap?sell=${SOL}&buy=${mint}`;

export function BuyPanel({ mint, ticker }: { mint: string; ticker: string | null }) {
  const [state, setState] = useState<"idle" | "loading" | "failed">("idle");
  const label = `Buy ${ticker ? `$${ticker}` : "token"}`;

  // shortcut: without a referral account there is no fee and no fund, so just link out.
  if (!REFERRAL) {
    return (
      <a href={jupiterUrl(mint)} target="_blank" rel="noopener noreferrer nofollow" className="btn-ghost">
        <span>Trade on Jupiter</span>
      </a>
    );
  }

  async function open() {
    setState("loading");
    try {
      await loadPlugin();
      window.Jupiter?.init({
        displayMode: "modal",
        branding: { name: "UpNComing" },
        formProps: { initialInputMint: SOL, initialOutputMint: mint, fixedMint: mint, referralAccount: REFERRAL, referralFee: FEE_BPS },
      });
      setState("idle");
    } catch {
      setState("failed");
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <button type="button" onClick={open} disabled={state === "loading"} className="btn-ghost" aria-busy={state === "loading"}>
        <span>{state === "loading" ? "Opening swap…" : label}</span>
      </button>
      {state === "failed" && (
        <p className="text-xs text-muted" role="alert">
          The swap didn&apos;t load.{" "}
          <a href={jupiterUrl(mint)} target="_blank" rel="noopener noreferrer nofollow">
            Open it on Jupiter instead
          </a>
          .
        </p>
      )}
    </div>
  );
}

export function BuyNote() {
  return (
    <p className="mt-2 text-xs text-muted">
      {REFERRAL ? (
        <>
          Swaps run through Jupiter from your own wallet; UpNComing never holds your funds. We charge {FEE_BPS / 100}%, and 30% of
          what we earn goes to the <Link href="/fund">people&apos;s fund</Link>, paid back to buyers who hold. Not advice.
        </>
      ) : (
        <>Opens Jupiter, an outside exchange. UpNComing never handles trades or funds, and this is not advice.</>
      )}
    </p>
  );
}
