"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

const BASE58 = /^[1-9A-HJ-NP-Za-km-z]{32,44}$/;

export function WalletForm({ initial = "" }: { initial?: string }) {
  const router = useRouter();
  const [value, setValue] = useState(initial);
  const [error, setError] = useState<string | null>(null);
  return (
    <form
      className="flex flex-col gap-2 sm:flex-row sm:items-end"
      onSubmit={(e) => {
        e.preventDefault();
        const addr = value.trim();
        if (!BASE58.test(addr)) {
          setError("That doesn't look like a Solana wallet address.");
          return;
        }
        setError(null);
        router.push(`/wallet/${addr}`);
      }}
    >
      <label className="flex flex-1 flex-col gap-1 text-sm">
        <span className="text-muted">Solana wallet address</span>
        <input
          value={value}
          onChange={(e) => setValue(e.target.value)}
          spellCheck={false}
          autoComplete="off"
          inputMode="text"
          placeholder="Paste an address, nothing to connect or sign"
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? "wallet-error" : undefined}
          className="rounded-md border border-border bg-bg px-2 py-2 font-mono text-sm text-text"
        />
      </label>
      <button type="submit" className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-bg">
        Check my bag
      </button>
      {error && (
        <p id="wallet-error" role="alert" className="text-sm text-red sm:basis-full">
          {error}
        </p>
      )}
    </form>
  );
}
