import { useState } from "react";
import type { Design, Results } from "../../shared/data";
import { eur } from "../../shared/format";
import { Bar } from "../../shared/ui";

const METRICS: { key: keyof Design; label: string; fmt: (v: number) => string; bad?: boolean; cmp?: string }[] = [
  { key: "net_eur", label: "Net value a year", fmt: eur, cmp: "net_eur" },
  { key: "engineer_days", label: "Engineer days", fmt: (v) => `${v.toFixed(0)} d`, cmp: "engineer_days" },
  { key: "p_at_5_later", label: "Precision at 5, later firms", fmt: (v) => v.toFixed(3), cmp: "p_at_5" },
  { key: "exposed_per_10k", label: "Exposing searches / 10k", fmt: (v) => v.toLocaleString("en-GB", { maximumFractionDigits: 0 }), bad: true, cmp: "exposed_per_10k" },
  { key: "regressions", label: "Model regressions shipped", fmt: (v) => v.toFixed(1), bad: true, cmp: "regressions" },
];

export function Designs({ data }: { data: Results }) {
  const [k, setK] = useState(0);
  const metric = METRICS[k]!;
  const S = data.results.strategies;
  const vals = data.order.map((s) => Number(S[s]?.[metric.key] ?? 0));
  const max = Math.max(...vals.map((v) => Math.max(v, 0)), 1e-9) * 1.1;
  const Y = data.results.years;
  return (
    <div>
      <div className="toggle" role="group" aria-label="Measure">
        {METRICS.map((m, i) => <button key={m.key} aria-pressed={i === k} onClick={() => setK(i)}>{m.label}</button>)}
      </div>
      <div className="scroll">
        <table className="table">
          <thead><tr><th>Design</th><th className="r">{metric.label}</th><th aria-hidden="true" /><th className="r">Years the foundry is better</th></tr></thead>
          <tbody>
            {data.order.map((s, i) => {
              const yb = metric.cmp ? data.results.compare[`${data.lead}_vs_${s}`]?.[metric.cmp]?.years_better : undefined;
              return (
                <tr key={s} className={s === data.lead ? "hi" : ""}>
                  <td>{data.names[s]}</td>
                  <td className="r num">{metric.fmt(vals[i]!)}</td>
                  <td><Bar value={vals[i]!} max={max} tone={s === data.lead ? "hi" : metric.bad ? "bad" : undefined} label={`${data.short[s]}: ${metric.fmt(vals[i]!)}`} /></td>
                  <td className="r num">{s === data.lead ? "–" : yb === undefined ? "" : `${yb} of ${Y}`}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
