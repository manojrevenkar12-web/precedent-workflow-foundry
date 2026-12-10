import type { Results } from "../../shared/data";
import { eur, pct } from "../../shared/format";
import { Figure } from "../../shared/ui";

export function Access({ data }: { data: Results }) {
  const S = data.results.strategies;
  const f = S.foundry!, sa = S.foundry_service_account!, cp = S.copy_paste!;
  const c = data.results.components;
  return (
    <div>
      <div className="figures">
        <Figure value={pct(c.service_exposed_share)} label="of searches through a service account show something the asker may not read" tone="bad" />
        <Figure value={sa.breach_per_10k.toFixed(0)} label="ethical-wall breaches per 10,000 searches through a service account" tone="bad" />
        <Figure value={pct(c.user_exposed_share)} label="of searches as the asker expose anything" tone="good" />
        <Figure value={cp.rfp_leaks.toFixed(0)} label="RFP entries a year naming a client without consent, copied workflow" tone="bad" />
      </div>
      <table className="table">
        <thead><tr><th>Identity</th><th className="r">Hit rate</th><th className="r">Exposing searches / 10k</th><th className="r">Wall breaches / 10k</th><th className="r">Net value</th></tr></thead>
        <tbody>
          <tr className="hi"><td>The asker (SSO header, MCP session)</td><td className="r num">{f.hit.toFixed(3)}</td><td className="r num">{f.exposed_per_10k.toFixed(0)}</td><td className="r num">{f.breach_per_10k.toFixed(0)}</td><td className="r num">{eur(f.net_eur)}</td></tr>
          <tr><td>A service account</td><td className="r num">{sa.hit.toFixed(3)}</td><td className="r num">{sa.exposed_per_10k.toLocaleString("en-GB", { maximumFractionDigits: 0 })}</td><td className="r num">{sa.breach_per_10k.toFixed(0)}</td><td className="r num">{eur(sa.net_eur)}</td></tr>
        </tbody>
      </table>
      <p className="lede" style={{ marginTop: "var(--space-4)" }}>The service account barely changes the hit rate, which is why it gets shipped. MCP tools here take no user argument and refuse one; a walled clause and a missing clause return the same answer.</p>
    </div>
  );
}
