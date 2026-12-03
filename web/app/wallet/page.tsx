import type { Metadata } from "next";
import { WalletForm } from "@/components/WalletForm";

export const metadata: Metadata = {
  title: "Check my bag",
  description: "Paste any Solana wallet address to see the evidence for every tracked startup token it holds. Read-only; nothing is stored.",
};

export default function WalletPage() {
  return (
    <div className="max-w-2xl space-y-4">
      <h1 className="text-2xl font-semibold">Check my bag</h1>
      <p className="text-muted">
        Paste any Solana wallet address to see the evidence for every tracked startup token it holds. It&apos;s read-only:
        there&apos;s nothing to connect or sign, and we don&apos;t store the address.
      </p>
      <WalletForm />
    </div>
  );
}
