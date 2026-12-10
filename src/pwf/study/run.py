"""
Run every design on the same simulated years and collect, besides the designs' results, what the real components did
on each firm: how often the adapter learned each DMS field from the KM labels, which retrieval the per-firm eval chose
and whether it was right on the test queries, how well the curation agent found stale precedents.
"""

from __future__ import annotations

import time

import numpy as np

from pwf.sim.run import run_year

LEAD = "foundry"
COMPARE = {
    "net_eur": "higher",
    "lawyer_hours": "higher",
    "engineer_days": "lower",
    "mean_live_week": "lower",
    "hit": "higher",
    "p_at_5": "higher",
    "exposed_per_10k": "lower",
    "breach_per_10k": "lower",
    "rfp_leaks": "lower",
    "regressions": "lower",
    "conflict_recall": "higher",
}
SCALARS = [
    "engineer_days",
    "firms_live",
    "mean_live_week",
    "lawyer_hours",
    "queries",
    "value_eur",
    "engineer_eur",
    "km_eur",
    "leak_eur",
    "conflict_eur",
    "net_eur",
    "exposed_per_10k",
    "breach_per_10k",
    "rfp_leaks",
    "missed_conflicts",
    "regressions",
    "hit",
    "p_at_5",
    "p_at_5_later",
    "gold_at_1",
    "rfp_precision",
    "conflict_recall",
    "conflict_recall_later",
]


def run_split(world: dict, cfg: dict, seed: int) -> dict:
    t0 = time.time()
    years = [seed * 1000 + i for i in range(world["years_per_split"])]
    per = {s: [] for s in cfg["strategies"]}
    comps, example = [], None
    for yi, y in enumerate(years):
        out, meas = run_year(world, cfg, y)
        for s, r in out.items():
            per[s].append(r)
        comps += meas["firms"]
        if yi == 0:
            example = {s: r["firms"] for s, r in out.items()} | {"measured": meas["firms"]}
    strategies = {s: {k: round(float(np.mean([r[k] for r in rs])), 4) for k in SCALARS} for s, rs in per.items()}
    compare = {}
    for other in per:
        if other == LEAD:
            continue
        c = {}
        for k, better in COMPARE.items():
            d = np.array([a[k] - b[k] for a, b in zip(per[LEAD], per[other])], dtype=float)
            ok = d < 0 if better == "lower" else d > 0
            c[k] = {"mean": round(float(d.mean()), 4), "years_better": int(ok.sum()), "years_equal": int((d == 0).sum())}
        compare[f"{LEAD}_vs_{other}"] = c
    learned = [f["adapters"]["learned"] for f in comps[0:]]
    later = [f["adapters"]["learned"] for i, f in enumerate(comps) if i % world["firms_per_year"] != 0]
    auto = [f["adapters"]["learned"] for f in comps]
    by_lang = {}
    for f in comps:
        by_lang.setdefault(f["language"], []).append(f["adapters"]["learned"]["precedent_auto"]["p_at_5"])
    components = {
        "firms": len(comps),
        "fields_learned": {k: round(float(np.mean([a["learned_fields"][k] for a in later])), 4) for k in ("final", "gold", "consent")},
        "retrieval_chosen_bm25": round(float(np.mean([a["chosen"] == "bm25" for a in auto])), 4),
        "retrieval_choice_right": round(float(np.mean([a["precedent_auto"]["p_at_5"] >= a["precedent_hybrid"]["p_at_5"] for a in auto])), 4),
        "curation_precision": round(float(np.mean([a["curation"]["precision"] for a in learned])), 4),
        "curation_recall": round(float(np.mean([a["curation"]["recall"] for a in learned])), 4),
        "stale_precedents": int(sum(a["curation"]["stale"] for a in learned)),
        "p_at_5_by_language": {k: round(float(np.mean(v)), 4) for k, v in sorted(by_lang.items())},
        "service_exposed_share": round(float(np.mean([a["precedent_service"]["exposed"] for a in auto])), 4),
        "user_exposed_share": round(float(np.mean([a["precedent_auto"]["exposed"] for a in auto])), 4),
        "copy_rfp_leak_share": round(
            float(np.mean([f["adapters"]["first"]["rfp"]["leak"] for i, f in enumerate(comps) if i % world["firms_per_year"]])), 4
        ),
    }
    f, b = strategies[LEAD], strategies["bespoke"]
    derived = {
        "days_ratio_vs_bespoke": round(f["engineer_days"] / b["engineer_days"], 4),
        "live_weeks_earlier_vs_bespoke": round(b["mean_live_week"] - f["mean_live_week"], 2),
        "net_gain_vs_bespoke_eur": round(f["net_eur"] - b["net_eur"]),
        "net_gain_vs_copy_eur": round(f["net_eur"] - strategies["copy_paste"]["net_eur"]),
        "hit_ratio_vs_bespoke": round(f["hit"] / b["hit"], 4),
        "regression_ratio_vs_no_gate": round(f["regressions"] / max(1e-9, strategies["foundry_no_gate"]["regressions"]), 4),
    }
    return {
        "seed": seed,
        "years": len(years),
        "firms_per_year": world["firms_per_year"],
        "strategies": strategies,
        "compare": compare,
        "derived": derived,
        "components": components,
        "example": example,
        "seconds": round(time.time() - t0, 1),
    }
