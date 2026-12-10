import type { Results } from "../../shared/data";
import { LANG, pct } from "../../shared/format";
import { Bar, Figure } from "../../shared/ui";

export function Components({ data }: { data: Results }) {
  const c = data.results.components;
  return (
    <div>
      <div className="figures">
        <Figure value={pct(c.fields_learned.final!)} label="of firms: executed-document field learned from labels" tone="good" />
        <Figure value={pct(c.fields_learned.consent!)} label="of firms: client-consent field learned" tone="good" />
        <Figure value={pct(c.retrieval_chosen_bm25)} label="of firms where the eval chose BM25 over hybrid" />
        <Figure value={`${pct(c.curation_recall)} / ${pct(c.curation_precision)}`} label={`recall and precision on ${c.stale_precedents} stale KM precedents`} tone="good" />
      </div>
      <table className="table" style={{ maxWidth: 560 }}>
        <thead><tr><th>Language</th><th className="r">Precision at 5</th><th aria-hidden="true" /></tr></thead>
        <tbody>
          {Object.entries(c.p_at_5_by_language).map(([lg, v]) => (
            <tr key={lg}><td>{LANG[lg] ?? lg}</td><td className="r num">{v.toFixed(3)}</td><td><Bar value={v} max={1} tone="hi" label={`${LANG[lg]}: ${v.toFixed(3)}`} /></td></tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
