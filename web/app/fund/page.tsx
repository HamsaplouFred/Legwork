import type { Metadata } from "next";

export const metadata: Metadata = {
  alternates: { canonical: "/fund" },
  title: "The people's fund",
  description: "Part of UpNComing's swap fees goes into a fund that pays buyers who hold, in the tokens the fund holds.",
};

// The numbers here match collectors/fund.py. Change both together.
export default function FundPage() {
  return (
    <div className="read-page">
      <h1 className="page-title">The people&apos;s fund</h1>
      <p>
        You can buy any token we cover that already trades, through a Jupiter swap on its project page. We take a small fee. Part
        of that fee goes into a fund that buys the tokens our buyers hold, and pays a share back to them every month.
      </p>

      <section aria-labelledby="how" className="space-y-2">
        <h2 id="how" className="section-title">
          How it works
        </h2>
        <ol className="list-decimal space-y-1 pl-5">
          <li><strong>30%</strong> of the swap fees we earn go into the fund.</li>
          <li>
            Each month the fund buys the tokens held by the <strong>most different wallets</strong> that bought through us. No
            single token gets more than <strong>20%</strong> of a month&apos;s buying.
          </li>
          <li>
            Each month <strong>half</strong> of everything the fund holds is paid out, in those tokens, to wallets that bought
            through us and <strong>still hold</strong> what they bought.
          </li>
        </ol>
      </section>

      <section aria-labelledby="share" className="space-y-2">
        <h2 id="share" className="section-title">
          Your share
        </h2>
        <p>Your share of a payout follows your score, and your score adds up, for each buy:</p>
        <ul className="list-disc space-y-1 pl-5">
          <li>the fee you paid on it,</li>
          <li>times the part of it you still hold (sold half, it counts half),</li>
          <li>times how long you&apos;ve held it: full after 30 days, half after 15.</li>
        </ul>
        <p>
          <strong>The limit:</strong> over all time, no wallet is paid more than <strong>half the fees it has paid</strong>. That
          makes trading just to collect payouts a losing game, however many wallets you use, and keeps the fund for people who
          actually hold. Anything above the limit stays in the fund.
        </p>
      </section>

      <section aria-labelledby="small-print" className="space-y-2">
        <h2 id="small-print" className="section-title">
          Small print
        </h2>
        <ul className="list-disc space-y-1 pl-5">
          <li>Swaps run through Jupiter from your own wallet. We never hold your funds or keys.</li>
          <li>Payouts are in the fund&apos;s tokens, whose prices go down as well as up. Tokens with no market price aren&apos;t paid out.</li>
          <li>The fund&apos;s buys follow what buyers hold, not our judgment. Nothing here is a recommendation or advice.</li>
        </ul>
      </section>
    </div>
  );
}
