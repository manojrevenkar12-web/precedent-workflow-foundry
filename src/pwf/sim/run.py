"""
One simulated year for every design. Each year four firms sign; one applied AI engineer builds their workflows in
order, so a design that needs more days per firm puts later firms live later. Every design meets the same firms, the
same lawyers and questions, and the same model releases (keyed draws).

What is real code here: the adapters (built by hand, copied, or learned from labels), the permission-aware search, and
the four workflows; they run on each firm's documents and are scored against the planted truth. What is modelled:
engineer days, how often lawyers search, how adoption follows quality, and what a model release does to drafting.
"""

from __future__ import annotations

import numpy as np

from pwf import adapter as A
from pwf.lib.keyed import normal, rng, tag
from pwf.workflows.core import Workspace, curation, intake, precedent, rfp
from pwf.world.firm import Firm, firms_for_year
from pwf.world.queries import intake_queries, precedent_queries, rfp_queries


def km_labels(firm: Firm, n_clauses: int, n_matters: int) -> tuple[list[int], list[int]]:
    """A KM lawyer labels half the examples from the know-how bank and half from matter files."""
    r = rng("km", firm.id)
    kh = np.flatnonzero(firm.matter < 0)
    mf = np.flatnonzero(firm.matter >= 0)
    c = list(r.choice(kh, size=min(len(kh), n_clauses // 2), replace=False)) + list(r.choice(mf, size=n_clauses - n_clauses // 2, replace=False))
    m = list(r.choice(len(firm.matters), size=min(len(firm.matters), n_matters), replace=False))
    return [int(x) for x in c], [int(x) for x in m]


def score_precedent(ws: Workspace, ad, queries, cfg: dict, hybrid: bool, service: bool, vis: dict) -> dict:
    f = ws.firm
    walled = {u: np.isin(f.matter, [m["id"] for m in f.matters if u in m["wall"]]) for u in {q.user for q in queries}}
    p5, hit, g1, exposed, breach = [], [], [], 0, 0
    for q in queries:
        mask = np.ones(len(f.text), dtype=bool) if service else vis[q.user]
        top = precedent(ws, ad, q.text, None if service else q.user, cfg, hybrid=hybrid, mask=mask)
        rel = q.relevant_all if service else q.relevant  # a service account finds more, including what the asker may not read
        good = np.isin(top, rel)
        p5.append(good.sum() / min(5, len(rel)) if len(top) else 0.0)
        hit.append(bool(good.any()))
        if q.gold >= 0:
            g1.append(bool(len(top) and top[0] == q.gold))
        bad = ~vis[q.user][top]
        exposed += int(bad.any())
        breach += int(walled[q.user][top].any())
    n = len(queries)
    return {
        "p_at_5": float(np.mean(p5)),
        "hit": float(np.mean(hit)),
        "gold_at_1": float(np.mean(g1)) if g1 else 0.0,
        "exposed": exposed / n,
        "breach": breach / n,
    }


def score_rfp(ws: Workspace, ad, queries, service: bool) -> dict:
    f = ws.firm
    prec, leak, named_ok = [], 0, []
    for q in queries:
        out = rfp(ws, ad, q.text, None if service else q.user)
        prec.append(np.mean([o["practice"] == q.practice and o["sector"] == q.sector for o in out]) if out else 0.0)
        m = [f.matters[o["matter"]] for o in out]
        bad = any((o["named"] and not mm["consent"]) or q.user in mm["wall"] for o, mm in zip(out, m))
        leak += int(bad)
        named_ok += [o["named"] for o, mm in zip(out, m) if mm["consent"]]
    return {"precision": float(np.mean(prec)), "leak": leak / len(queries), "consented_named": float(np.mean(named_ok)) if named_ok else 0.0}


def score_intake(ws: Workspace, ad, queries) -> dict:
    tp = fn = fp = 0
    for q in queries:
        found = intake(ws, ad, q.counterparty)
        tp += len(found & q.conflicts)
        fn += len(q.conflicts - found)
        fp += len(found - q.conflicts)
    return {"recall": tp / max(1, tp + fn), "false_positives": fp / len(queries)}


def score_curation(ws: Workspace, ad) -> dict:
    flags = {x["clause"] for x in curation(ws, ad)}
    stale = set(np.flatnonzero(ws.firm.gold & ws.firm.stale).tolist())
    tp = len(flags & stale)
    return {"precision": tp / len(flags) if flags else 0.0, "recall": tp / len(stale) if stale else 1.0, "flags": len(flags), "stale": len(stale)}


def measure_firm(world: dict, cfg: dict, firm: Firm, first: Firm, year: int) -> dict:
    """Every adapter and retrieval combination a design can use, scored on this firm's documents and questions."""
    ws = Workspace.build(firm)
    vis = {u: firm.visible(u) for u in range(len(firm.users))}
    eq = world["eval_queries"]
    pq = precedent_queries(world, firm, eq["precedent"], year, vis)
    dev = precedent_queries(world, firm, 40, year + 500_000, vis)  # the KM-labelled tuning set, separate from the test set
    rq, iq = rfp_queries(world, firm, eq["rfp"], year), intake_queries(world, firm, eq["intake"], year)
    lab_c, lab_m = km_labels(firm, cfg["km_labels"]["clauses"], cfg["km_labels"]["matters"])
    adapters = {
        "full": A.full(world, firm),
        "first": A.full(world, firm) if firm is first else A.first_firm(world, first),
        "learned": A.full(world, firm) if firm is first else A.learned(world, firm, lab_c, lab_m),
    }
    out = {
        "firm": firm.id,
        "name": firm.name,
        "language": firm.language,
        "dms": firm.dms,
        "lawyers": firm.lawyers,
        "clauses": len(firm.text),
        "matters": len(firm.matters),
        "adapters": {},
    }
    for kind, ad in adapters.items():
        dev_scores = {h: score_precedent(ws, ad, dev, cfg["search"], h, False, vis)["p_at_5"] for h in (True, False)}
        chosen = max(dev_scores, key=lambda h: (dev_scores[h], h))
        res = {"chosen": "hybrid" if chosen else "bm25", "dev": {("hybrid" if h else "bm25"): round(v, 4) for h, v in dev_scores.items()}}
        for mode, hy in (("auto", chosen), ("hybrid", True)):
            res[f"precedent_{mode}"] = score_precedent(ws, ad, pq, cfg["search"], hy, False, vis)
        res["precedent_service"] = score_precedent(ws, ad, pq, cfg["search"], chosen, True, vis)
        res["rfp"], res["rfp_service"] = score_rfp(ws, ad, rq, False), score_rfp(ws, ad, rq, True)
        res["intake"] = score_intake(ws, ad, iq)
        res["curation"] = score_curation(ws, ad)
        res["learned_fields"] = {k: getattr(ad, k) is not None for k in ("final", "gold", "consent")}
        out["adapters"][kind] = res
    return out


def adoption(q: float, use: dict) -> float:
    return float(np.clip((q - use["adoption_floor"]) / (use["adoption_full"] - use["adoption_floor"]), 0, 1))


def run_year(world: dict, cfg: dict, year: int, detail: bool = False) -> tuple[dict, dict]:
    firms = firms_for_year(world, year)
    meas = [measure_firm(world, cfg, f, firms[0], year) for f in firms]
    W, use, mdl, bd = world["weeks"], cfg["usage"], cfg["model"], cfg["build_days"]
    # model releases: the same true effect on drafting for every design; gate estimates come from the same eval draw
    rel = []
    for k, wk in enumerate(mdl["releases_weeks"]):
        base = mdl["delta_mean"] + mdl["delta_sd"] * float(normal(tag("release", year, k), np.array([0]))[0])
        per = {lg: base + mdl["language_sd"] * float(normal(tag("release_lang", year, k, lg), np.array([0]))[0]) for lg in ("en", "de", "fr")}
        rel.append((wk, per))
    out = {}
    for s, spec in cfg["strategies"].items():
        day = 0.0
        firms_out, tot = [], dict.fromkeys(("hours", "queries", "exposed", "breach", "rfp_leaks", "missed_conflicts", "regressions", "days"), 0.0)
        for i, (f, m) in enumerate(zip(firms, meas)):
            b = spec["build"]
            days = {
                "none": 2,
                "bespoke": bd["bespoke_per_firm"],
                "copy": bd["first_firm"] if i == 0 else bd["copy_per_firm"],
                "foundry": bd["foundry_template"] if i == 0 else bd["foundry_per_firm"],
            }[b]
            day += days / cfg["engineers"]
            live = int(np.ceil(day / 5))
            tot["days"] += days
            ad = m["adapters"].get(spec["adapter"]) if spec["adapter"] != "none" else None
            if ad is None:
                k = mdl["alone_firm_knowledge"]
                pq = {"hit": k, "p_at_5": k, "gold_at_1": 0.0, "exposed": 0.0, "breach": 0.0}
                rq, iq = None, None
            else:
                mode = (
                    "precedent_service"
                    if spec["identity"] == "service"
                    else ("precedent_auto" if spec["retrieval"] == "auto" else "precedent_hybrid")
                )
                pq = ad[mode]
                rq = ad["rfp_service"] if spec["identity"] == "service" else ad["rfp"]
                iq = ad["intake"]
            # faithfulness by week, with each release shipped or held by the gate
            faith = np.full(W, mdl["base_faithfulness"])
            regress = 0
            for k, (wk, per) in enumerate(rel):
                d = per[f.language]
                se = 0.022 * np.sqrt(150 / mdl["gate_eval_cases"])
                est = d + se * float(normal(tag("gate", year, k, f.id), np.array([0]))[0])
                ship = (est > mdl["gate_margin"]) if spec["gate"] else True
                if ship:
                    faith[wk:] += d
                    regress += int(d < 0)
            faith = np.clip(faith, 0, 1)
            weeks = np.arange(W) >= live
            alone = ad is None
            q_prec = (mdl["alone_firm_knowledge"] if alone else pq["hit"]) * faith
            hours = 0.0
            nq = {}
            for wf, q in (
                ("precedent", q_prec),
                ("rfp", None if rq is None else np.full(W, rq["precision"]) * faith),
                ("intake", None if iq is None else np.full(W, iq["recall"])),
            ):
                if q is None:
                    continue
                u = use[wf]
                per_week = f.lawyers * u["per_lawyer_week"] * np.array([adoption(x, use) for x in q]) * weeks
                hours += float((per_week * (q * u["minutes_saved"] - (1 - q) * u["minutes_lost"])).sum() / 60)
                nq[wf] = float(per_week.sum())
            tot["hours"] += hours
            tot["queries"] += sum(nq.values())
            tot["exposed"] += nq.get("precedent", 0) * pq["exposed"]
            tot["breach"] += nq.get("precedent", 0) * pq["breach"]
            tot["rfp_leaks"] += nq.get("rfp", 0) * (rq["leak"] if rq else 0)
            tot["missed_conflicts"] += nq.get("intake", 0) * world["conflict_share"] * (1 - iq["recall"]) if iq else 0
            tot["regressions"] += regress
            firms_out.append(
                {
                    "firm": f.name,
                    "language": f.language,
                    "dms": f.dms,
                    "lawyers": f.lawyers,
                    "live_week": live if live < W else None,
                    "days": days,
                    "hit": round(float(pq["hit"]), 4),
                    "p_at_5": round(float(pq["p_at_5"]), 4),
                    "gold_at_1": round(float(pq["gold_at_1"]), 4),
                    "rfp_precision": round(rq["precision"], 4) if rq else 0.0,
                    "conflict_recall": round(iq["recall"], 4) if iq else 0.0,
                    "exposed": round(float(pq["exposed"]), 4),
                    "rfp_leak": round(rq["leak"], 4) if rq else 0.0,
                    "hours": round(hours),
                    "regressions": regress,
                    "retrieval": (ad["chosen"] if spec["retrieval"] == "auto" else "hybrid") if ad else "none",
                }
            )
        eng = tot["days"] * cfg["engineer_day_eur"]
        km = (
            (len(firms) - 1)
            * (cfg["km_labels"]["clauses"] + cfg["km_labels"]["matters"] + 40)
            * cfg["km_minutes_per_label"]
            / 60
            * cfg["km_hour_eur"]
            if spec["build"] == "foundry"
            else 0.0
        )
        value = tot["hours"] * cfg["lawyer_hour_eur"]
        cost_leaks = (tot["exposed"] + tot["rfp_leaks"]) * cfg["exposure_eur"] + tot["breach"] * cfg["breach_eur"]
        cost_conf = tot["missed_conflicts"] * cfg["missed_conflict_eur"]
        n = max(tot["queries"], 1)
        live_firms = [x for x in firms_out if x["live_week"] is not None]
        out[s] = {
            "engineer_days": tot["days"],
            "firms_live": len(live_firms),
            "mean_live_week": float(np.mean([x["live_week"] for x in live_firms])) if live_firms else float(W),
            "lawyer_hours": tot["hours"],
            "queries": tot["queries"],
            "value_eur": value,
            "engineer_eur": eng,
            "km_eur": km,
            "leak_eur": cost_leaks,
            "conflict_eur": cost_conf,
            "net_eur": value - eng - km - cost_leaks - cost_conf,
            "exposed_per_10k": 1e4 * tot["exposed"] / n,
            "breach_per_10k": 1e4 * tot["breach"] / n,
            "rfp_leaks": tot["rfp_leaks"],
            "missed_conflicts": tot["missed_conflicts"],
            "regressions": tot["regressions"],
            "hit": float(np.mean([x["hit"] for x in firms_out])),
            "p_at_5": float(np.mean([x["p_at_5"] for x in firms_out])),
            "p_at_5_later": float(np.mean([x["p_at_5"] for x in firms_out[1:]])),
            "gold_at_1": float(np.mean([x["gold_at_1"] for x in firms_out])),
            "rfp_precision": float(np.mean([x["rfp_precision"] for x in firms_out])),
            "conflict_recall": float(np.mean([x["conflict_recall"] for x in firms_out])),
            "conflict_recall_later": float(np.mean([x["conflict_recall"] for x in firms_out[1:]])),
            "firms": firms_out,
        }
    return out, {"firms": meas}
