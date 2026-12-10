import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useState } from "react";
import type { Firm, Results } from "../../shared/data";
import { DMS, LANG, pct } from "../../shared/format";
import { EmptyState } from "../../shared/ui";
import "./firms.css";

const SHOWN = ["bespoke", "copy_paste", "foundry"] as const;
const FIELD: Record<string, string> = { final: "Executed documents", gold: "KM precedents", consent: "Client consent" };

function Track({ firm }: { firm: Firm }) {
  return (
    <div className="track" role="img" aria-label={`Go-live weeks for ${firm.name}`}>
      {SHOWN.map((s) => {
        const w = firm.designs[s]?.live_week;
        return (
          <div key={s} className={`track-row t-${s}`}>
            <span className="track-bar" style={{ width: `${w === null || w === undefined ? 100 : (100 * w) / 52}%` }} />
            <span className="track-label num">{w === null || w === undefined ? "not live" : `wk ${w}`}</span>
          </div>
        );
      })}
    </div>
  );
}

function Detail({ firm, data }: { firm: Firm; data: Results }) {
  const learned = firm.adapters.learned!;
  const copied = firm.adapters.first!;
  return (
    <div className="firm-detail">
      <section>
        <h3>What the adapter learned from 52 labels</h3>
        <ul className="fields">
          {Object.entries(learned.learned_fields).map(([k, ok]) => (
            <li key={k} className={ok ? "ok" : "no"}><span aria-hidden="true">{ok ? "✓" : "✗"}</span> {FIELD[k] ?? k}</li>
          ))}
        </ul>
        <p className="small">Retrieval chosen on 40 labelled searches: <b>{learned.chosen}</b> (precision {Object.entries(learned.dev).map(([k, v]) => `${k} ${v.toFixed(2)}`).join(", ")}).</p>
      </section>
      <section>
        <h3>Copied from the first firm</h3>
        <p className="small">RFP drafts that named a client without consent: <b className="t-wrong">{pct(copied.rfp.leak)}</b>, against {pct(learned.rfp.leak)} with the learned adapter. Conflicts found: {pct(copied.intake.recall)} against {pct(learned.intake.recall)}.</p>
      </section>
      <section>
        <h3>Searching as a service account</h3>
        <p className="small">Searches that showed something the asker may not read: <b className="t-wrong">{pct(learned.service_exposed)}</b>. As the asker: 0%.</p>
      </section>
      <section>
        <h3>Curation agent</h3>
        <p className="small">{learned.curation.flags} KM precedents flagged as no longer signed; {learned.curation.stale} are truly stale. Precision {pct(learned.curation.precision)}, recall {pct(learned.curation.recall)}.</p>
      </section>
      <p className="small muted">{data.names.foundry}.</p>
    </div>
  );
}

export function Firms({ data }: { data: Results }) {
  const [open, setOpen] = useState<string | null>(null);
  const reduce = useReducedMotion();
  if (data.firms.length === 0) return <EmptyState title="No firms in the results">Run <code>pwf dev</code> and <code>pwf export</code>.</EmptyState>;
  return (
    <div>
      <div className="legend" aria-hidden="true">
        {SHOWN.map((s) => <span key={s} className={`key k-${s}`}>{data.short[s]}</span>)}
      </div>
      <ul className="firms">
        {data.firms.map((f, i) => {
          const isOpen = open === f.name;
          return (
            <li key={f.name} className={isOpen ? "open" : ""}>
              <button className="firm" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : f.name)}>
                <span className="firm-name">{f.name}<small>{i === 0 ? "first firm of the year · " : ""}{LANG[f.language]} · {DMS[f.dms]} · {f.lawyers.toLocaleString("en-GB")} lawyers</small></span>
                <span className="firm-precision">
                  {SHOWN.map((s) => (
                    <span key={s} className={`prec t-${s}`}>
                      <span className="prec-bar" style={{ width: `${100 * (f.designs[s]?.p_at_5 ?? 0)}%` }} />
                      <span className="num">{(f.designs[s]?.p_at_5 ?? 0).toFixed(2)}</span>
                    </span>
                  ))}
                </span>
                <Track firm={f} />
              </button>
              <AnimatePresence initial={false}>
                {isOpen && (
                  <motion.div initial={reduce ? { opacity: 0 } : { opacity: 0, height: 0 }} animate={reduce ? { opacity: 1 } : { opacity: 1, height: "auto" }}
                    exit={reduce ? { opacity: 0 } : { opacity: 0, height: 0 }} transition={{ duration: 0.26, ease: [0.2, 0, 0, 1] }} style={{ overflow: "hidden" }}>
                    <Detail firm={f} data={data} />
                  </motion.div>
                )}
              </AnimatePresence>
            </li>
          );
        })}
      </ul>
      <p className="small muted">Left: precedent precision at 5. Right: the week each firm went live in the first simulated year.</p>
    </div>
  );
}
