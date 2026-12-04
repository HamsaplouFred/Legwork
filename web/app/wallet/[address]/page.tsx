import type { Metadata } from "next";
import Link from "next/link";
import { CoverageBars, FlagCounts, Unknown } from "@/components/ui";
import { WalletForm } from "@/components/WalletForm";
import { projectsByMint } from "@/lib/data";
import { count, shortAddress, usd } from "@/lib/format";
import { isSolanaAddress, tokenBalances, type Balance } from "@/lib/solana";

// Always live, never cached or prerendered: the address is never stored.
export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Wallet check",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};

export default async function WalletResultPage(props: PageProps<"/wallet/[address]">) {
  const { address } = await props.params;
  const valid = isSolanaAddress(address);
  let balances: Balance[] = [];
  let error: string | null = null;
  if (valid) {
    try {
      balances = await tokenBalances(address);
    } catch {
      error = "We couldn't read this wallet from the Solana RPC just now. Try again in a minute.";
    }
  }
  const byMint = valid && !error ? await projectsByMint() : new Map();
  const tracked = balances.filter((b) => byMint.has(b.mint));
  const untracked = balances.length - tracked.length;

  return (
    <div className="space-y-8 pt-4">
      <h1 className="page-title">Check my bag</h1>
      <div className="depth-rule" aria-hidden />
      <WalletForm initial={valid ? address : ""} />
      {!valid ? (
        <p className="text-red" role="alert">
          That isn&apos;t a valid Solana address.
        </p>
      ) : error ? (
        <p className="text-red" role="alert">
          {error}
        </p>
      ) : (
        <>
          <p className="text-sm text-muted">
            Wallet <span className="font-mono">{shortAddress(address)}</span> holds {count(tracked.length)} tracked startup token
            {tracked.length === 1 ? "" : "s"}
            {untracked > 0 && ` and ${count(untracked)} other token${untracked === 1 ? "" : "s"} we don't track`}. Read-only; this
            address isn&apos;t stored.
          </p>
          {tracked.length === 0 ? (
            <p className="text-sm">
              None of this wallet&apos;s tokens are startup tokens we track. <Link href="/discover">See what we track</Link>.
            </p>
          ) : (
            <ul className="grid gap-3 md:grid-cols-2">
              {tracked.map((b) => {
                const p = byMint.get(b.mint)!;
                return (
                  <li key={b.mint} className="panel">
                    <div className="flex items-baseline justify-between gap-2">
                      <Link href={`/p/${p.slug}`} className="text-lg font-semibold text-text hover:text-accent">
                        {p.name}
                      </Link>
                      <span className="tabular text-sm text-muted">
                        {count(Math.round(b.amount * 100) / 100)} {p.ticker ? `$${p.ticker}` : ""}
                      </span>
                    </div>
                    <p className="mb-3 text-xs text-muted">{p.launchpad}</p>
                    <CoverageBars coverage={p.coverage} />
                    <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-sm">
                      <FlagCounts red={p.red} green={p.green} unknown={p.unknown} />
                      <span className="tabular text-muted">
                        Liquidity {p.noPool ? "no pool" : p.liquidity.value !== null ? usd(p.liquidity.value, { compact: true }) : <Unknown />}
                      </span>
                    </div>
                    <Link href={`/p/${p.slug}`} className="mt-2 inline-block text-sm">
                      Full evidence →
                    </Link>
                  </li>
                );
              })}
            </ul>
          )}
        </>
      )}
    </div>
  );
}
