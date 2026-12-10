import { useCallback, useEffect, useState } from "react";

/* Shapes of dashboard/public/data/results.json as `pwf export` writes it. Only the fields the dashboard shows. */
export interface Design {
  engineer_days: number; firms_live: number; mean_live_week: number; lawyer_hours: number; queries: number; value_eur: number;
  net_eur: number; exposed_per_10k: number; breach_per_10k: number; rfp_leaks: number; missed_conflicts: number; regressions: number;
  hit: number; p_at_5: number; p_at_5_later: number; gold_at_1: number; rfp_precision: number; conflict_recall: number;
  conflict_recall_later: number; leak_eur: number;
}
export interface Cmp { mean: number; years_better: number }
export interface FirmDesign {
  firm: string; live_week: number | null; days: number; hit: number; p_at_5: number; gold_at_1: number; rfp_precision: number;
  conflict_recall: number; exposed: number; rfp_leak: number; hours: number; regressions: number; retrieval: string;
}
export interface AdapterResult {
  chosen: string; dev: Record<string, number>; learned_fields: Record<string, boolean>;
  curation: { precision: number; recall: number; flags: number; stale: number };
  rfp: { precision: number; leak: number }; intake: { recall: number }; service_exposed: number;
}
export interface Firm {
  name: string; language: string; dms: string; lawyers: number; clauses: number; matters: number;
  designs: Record<string, FirmDesign>; adapters: Record<string, AdapterResult>;
}
export interface Claim { id: string; text: string; holds: boolean }
export interface Results {
  split: string; names: Record<string, string>; short: Record<string, string>; order: string[]; lead: string;
  results: {
    seed: number; years: number; firms_per_year: number; strategies: Record<string, Design>; compare: Record<string, Record<string, Cmp>>;
    derived: { days_ratio_vs_bespoke: number; live_weeks_earlier_vs_bespoke: number; net_gain_vs_bespoke_eur: number; net_gain_vs_copy_eur: number };
    components: {
      firms: number; fields_learned: Record<string, number>; retrieval_chosen_bm25: number; retrieval_choice_right: number;
      curation_precision: number; curation_recall: number; stale_precedents: number; p_at_5_by_language: Record<string, number>;
      service_exposed_share: number; user_exposed_share: number; copy_rfp_leak_share: number;
    };
  };
  firms: Firm[];
  claims: { held: number; total: number; claims: Claim[] } | null;
}

export type Load<T> = { state: "loading" } | { state: "error"; message: string } | { state: "empty" } | { state: "ready"; data: T };

export function useJson<T>(path: string, isEmpty: (d: T) => boolean = () => false): Load<T> & { retry: () => void } {
  const [load, setLoad] = useState<Load<T>>({ state: "loading" });
  const [attempt, setAttempt] = useState(0);
  const retry = useCallback(() => setAttempt((a) => a + 1), []);
  useEffect(() => {
    let live = true;
    setLoad({ state: "loading" });
    fetch(path)
      .then(async (r) => {
        if (r.status === 404) { if (live) setLoad({ state: "empty" }); return; }
        if (!r.ok) throw new Error(`${path} answered HTTP ${r.status}`);
        const data = (await r.json()) as T;
        if (live) setLoad(isEmpty(data) ? { state: "empty" } : { state: "ready", data });
      })
      .catch((e: Error) => { if (live) setLoad({ state: "error", message: e.message }); });
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, attempt]);
  return { ...load, retry } as Load<T> & { retry: () => void };
}
