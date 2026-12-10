"""Generate README.md and docs/charts/*.svg from results/. Edit docs/README.template.md, never README.md."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

NAMES = {
    "model_alone": "A frontier model with no firm search",
    "bespoke": "Bespoke: each firm's workflows built from scratch",
    "copy_paste": "Copy-paste: the first firm's workflows copied unchanged",
    "foundry": "Foundry: templates, learned firm adapters, per-firm evals and gates",
    "foundry_service_account": "Foundry, but searching with a service account",
    "foundry_no_gate": "Foundry without the per-firm model gate",
    "foundry_fixed_hybrid": "Foundry, always hybrid retrieval (no per-firm choice)",
}
SHORT = {"model_alone": "Model alone", "bespoke": "Bespoke", "copy_paste": "Copy-paste", "foundry": "Foundry",
         "foundry_service_account": "Service account", "foundry_no_gate": "No model gate", "foundry_fixed_hybrid": "Always hybrid"}
ORDER = list(NAMES)
LEAD = "foundry"
INK, MUTED, HI, BASE, BAD, RULE = "#1d1b2e", "#5f5c6e", "#5a3e85", "#cfcbd8", "#a8322d", "#e7e4ec"


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _svg(w: int, h: int, body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{_esc(title)}" '
            f'font-family="Source Sans 3, Helvetica, Arial, sans-serif"><rect width="{w}" height="{h}" fill="#ffffff"/>{body}</svg>\n')


def bars(rows: list[tuple[str, float, bool]], title: str, fmt, w=720, x0=230, maxv=None, colour=HI) -> str:
    h = 46 + 30 * len(rows)
    maxv = maxv or max(abs(v) for _, v, _ in rows) * 1.15
    body = f'<text x="16" y="26" font-size="15" font-weight="600" fill="{INK}">{_esc(title)}</text>'
    for k, (label, v, hi) in enumerate(rows):
        y = 44 + 30 * k
        bw = (w - x0 - 90) * max(v, 0) / maxv
        body += f'<text x="{x0 - 10}" y="{y + 15}" font-size="13" text-anchor="end" fill="{INK if hi else MUTED}" font-weight="{600 if hi else 400}">{_esc(label)}</text>'
        body += f'<rect x="{x0}" y="{y + 3}" width="{max(bw, 1):.1f}" height="18" rx="3" fill="{colour if hi else BASE}"/>'
        body += f'<text x="{x0 + bw + 8:.1f}" y="{y + 16}" font-size="13" fill="{INK}">{fmt(v)}</text>'
    return _svg(w, h, body, title)


def lines(series: list[tuple[str, list[tuple[int, float]], bool]], title: str, w=720, h=320, fmt=lambda v: f"€{v:.0f}", xlabel="", ymin0=True) -> str:
    x0, y0, x1, y1 = 60, 50, w - 130, h - 50
    allx = [x for _, pts, _ in series for x, _ in pts]
    ally = [y for _, pts, _ in series for _, y in pts]
    xmin, xmax = min(allx), max(allx)
    ymin = min(0.0, min(ally)) if ymin0 else min(ally) - 0.02
    ymax = max(ally) * 1.1 if ymin0 else max(ally) + 0.02
    X = lambda v: x0 + (x1 - x0) * (v - xmin) / max(xmax - xmin, 1)
    Y = lambda v: y1 - (y1 - y0) * (v - ymin) / (ymax - ymin)
    body = f'<text x="16" y="26" font-size="15" font-weight="600" fill="{INK}">{_esc(title)}</text>'
    body += f'<line x1="{x0}" y1="{Y(0):.1f}" x2="{x1}" y2="{Y(0):.1f}" stroke="{RULE}"/>'
    for k in range(5):
        v = ymin + (ymax - ymin) * k / 4
        body += f'<text x="{x0 - 8}" y="{Y(v) + 4:.1f}" font-size="11" text-anchor="end" fill="{MUTED}">{fmt(v)}</text>'
    for x in range(xmin, xmax + 1, max(1, (xmax - xmin) // 8)):
        body += f'<text x="{X(x):.1f}" y="{y1 + 18}" font-size="11" text-anchor="middle" fill="{MUTED}">{xlabel} {x}</text>'
    labels = []
    for label, pts, hl in sorted(series, key=lambda s: s[2]):
        if not pts:
            continue
        c = HI if hl else BASE
        d = " ".join(f"{'M' if i == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for i, (x, y) in enumerate(pts))
        body += f'<path d="{d}" fill="none" stroke="{c}" stroke-width="2.5"/>'
        lx, ly = pts[-1]
        labels.append([Y(ly) + 4, X(lx) + 10, label, hl])
    labels.sort()
    for k in range(1, len(labels)):
        labels[k][0] = max(labels[k][0], labels[k - 1][0] + 14)
    for ly, lx, label, hl in labels:
        body += f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="12" fill="{INK if hl else MUTED}">{_esc(label)}</text>'
    return _svg(w, h, body, title)








def _eur(v: float, d: int = 2) -> str:
    if abs(v) >= 1e6:
        return f"€{v / 1e6:,.2f}m"
    if abs(v) >= 1e4:
        return f"€{v / 1000:,.0f}k"
    return f"€{v:,.{d}f}"


def _pct(v: float, d: int = 1) -> str:
    return f"{100 * v:.{d}f}%"


def _eur(v: float) -> str:
    s = "−" if v < 0 else ""
    a = abs(v)
    return s + (f"€{a / 1e6:,.2f}m" if a >= 1e6 else f"€{a / 1000:,.0f}k")


def _pct(v: float, d: int = 1) -> str:
    return f"{100 * v:.{d}f}%"


def render(root: Path) -> None:
    res = root / "results"
    split = "heldout" if (res / "heldout.json").exists() else "dev"
    r = json.loads((res / f"{split}.json").read_text())
    cl = json.loads((res / f"claims-{split}.json").read_text()) if (res / f"claims-{split}.json").exists() else None
    plat = yaml.safe_load((root / "configs/platform.yml").read_text())
    S, C, D, K, Y = r["strategies"], r["compare"], r["derived"], r["components"], r["years"]
    charts = root / "docs/charts"
    charts.mkdir(parents=True, exist_ok=True)
    rows = lambda m: [(SHORT[k], S[k][m], k == LEAD) for k in ORDER]
    (charts / "net.svg").write_text(bars([(a, max(v, 0), h) for a, v, h in rows("net_eur")], "Net value per year (negative shown as zero)", _eur))
    (charts / "days.svg").write_text(bars(rows("engineer_days"), "Engineer days for four firms", lambda v: f"{v:.0f} d"))
    (charts / "precision.svg").write_text(bars(rows("p_at_5_later"), "Precedent precision at 5, at the firms after the first", lambda v: f"{v:.2f}", maxv=1.1))
    (charts / "exposure.svg").write_text(bars(rows("exposed_per_10k"), "Searches showing something the asker may not read, per 10,000", lambda v: f"{v:,.0f}",
                                              colour=BAD))
    ex = r["example"]
    W = 52

    def live_curve(s):
        weeks = sorted(f["live_week"] for f in ex[s] if f["live_week"] is not None)
        return [(w, sum(1 for x in weeks if x <= w)) for w in range(0, W + 1, 2)]
    series = [(SHORT[s], live_curve(s), s == LEAD) for s in ("bespoke", "copy_paste", LEAD)]
    (charts / "live.svg").write_text(lines(series, "Firms live through the first simulated year", fmt=lambda v: f"{v:.0f}", xlabel="wk"))

    def row(k):
        x = S[k]
        return (f"| {NAMES[k]} | {x['engineer_days']:.0f} | {x['mean_live_week']:.1f} | {x['hit']:.3f} | {x['p_at_5_later']:.3f} | "
                f"{x['conflict_recall_later']:.2f} | {x['exposed_per_10k']:,.0f} | {x['breach_per_10k']:.0f} | {x['rfp_leaks']:.0f} | "
                f"{x['regressions']:.1f} | {x['lawyer_hours']:,.0f} | {_eur(x['net_eur'])} |")
    table = "\n".join(row(k) for k in ORDER)
    cmp_rows = []
    for k in ORDER:
        if k == LEAD:
            continue
        c = C[f"{LEAD}_vs_{k}"]
        cmp_rows.append(f"| {NAMES[k]} | {_eur(c['net_eur']['mean'])} ({c['net_eur']['years_better']}/{Y}) | "
                        f"{c['p_at_5']['mean']:+.3f} ({c['p_at_5']['years_better']}/{Y}) | {c['engineer_days']['mean']:+.0f} ({c['engineer_days']['years_better']}/{Y}) |")
    meas = ex["measured"]
    firm_rows = []
    for m, fo, fc, fb in zip(meas, ex[LEAD], ex["copy_paste"], ex["bespoke"]):
        firm_rows.append(f"| {m['name']} | {m['language']} | {m['dms']} | {m['lawyers']:,} | {m['clauses']:,} | {fb['p_at_5']:.2f} | {fc['p_at_5']:.2f} | "
                         f"{fo['p_at_5']:.2f} | {fo['retrieval']} | {fb['live_week']} | {fo['live_week']} |")
    claims_md = "\n".join(f"- {'✅' if x['holds'] else '❌'} **{x['id']}**: {x['text']}" for x in cl["claims"]) if cl else "Not evaluated yet."
    f, b, cp, sa = S[LEAD], S["bespoke"], S["copy_paste"], S["foundry_service_account"]
    vals = {
        "split": "held-out" if split == "heldout" else "dev", "seed": r["seed"], "years": Y, "seconds": r["seconds"], "firms": r["firms_per_year"],
        "table": table, "cmp_table": "\n".join(cmp_rows), "firm_rows": "\n".join(firm_rows), "claims": claims_md,
        "held": f"{cl['held']} of {cl['total']}" if cl else "–",
        "days_f": f"{f['engineer_days']:.0f}", "days_b": f"{b['engineer_days']:.0f}", "days_c": f"{cp['engineer_days']:.0f}",
        "days_ratio": _pct(D["days_ratio_vs_bespoke"], 0), "wk_f": f"{f['mean_live_week']:.1f}", "wk_b": f"{b['mean_live_week']:.1f}",
        "wk_gain": f"{D['live_weeks_earlier_vs_bespoke']:.1f}", "hit_f": f"{f['hit']:.3f}", "hit_b": f"{b['hit']:.3f}",
        "p5_f": f"{f['p_at_5']:.2f}", "p5l_f": f"{f['p_at_5_later']:.2f}", "p5l_c": f"{cp['p_at_5_later']:.2f}",
        "p5_h": f"{S['foundry_fixed_hybrid']['p_at_5']:.2f}", "g1_f": _pct(f["gold_at_1"], 0), "g1_c": _pct(cp["gold_at_1"], 0),
        "cr_c": _pct(cp["conflict_recall_later"], 0), "cr_f": _pct(f["conflict_recall_later"], 0), "rfpl_c": f"{cp['rfp_leaks']:.0f}",
        "miss_c": f"{cp['missed_conflicts']:.0f}", "hours_f": f"{f['lawyer_hours']:,.0f}", "hours_b": f"{b['lawyer_hours']:,.0f}",
        "hours_c": f"{cp['lawyer_hours']:,.0f}",
        "net_f": _eur(f["net_eur"]), "net_b": _eur(b["net_eur"]), "net_c": _eur(cp["net_eur"]), "net_sa": _eur(sa["net_eur"]),
        "gain_b": _eur(D["net_gain_vs_bespoke_eur"]), "gain_c": _eur(D["net_gain_vs_copy_eur"]),
        "exp_sa": f"{sa['exposed_per_10k']:,.0f}", "br_sa": f"{sa['breach_per_10k']:.0f}", "hit_sa": f"{sa['hit']:.3f}",
        "reg_f": f"{f['regressions']:.1f}", "reg_ng": f"{S['foundry_no_gate']['regressions']:.1f}",
        "fl_final": _pct(K["fields_learned"]["final"], 0), "fl_gold": _pct(K["fields_learned"]["gold"], 0), "fl_consent": _pct(K["fields_learned"]["consent"], 0),
        "bm25_share": _pct(K["retrieval_chosen_bm25"], 0), "choice_right": _pct(K["retrieval_choice_right"], 0),
        "cur_p": _pct(K["curation_precision"], 0), "cur_r": _pct(K["curation_recall"], 0), "stale": f"{K['stale_precedents']:,}",
        "p5_de": f"{K['p_at_5_by_language']['de']:.2f}", "p5_en": f"{K['p_at_5_by_language']['en']:.2f}", "p5_fr": f"{K['p_at_5_by_language']['fr']:.2f}",
        "rfp_f": _pct(f["rfp_precision"], 0), "nfirms": K["firms"], "alone": f"{S['model_alone']['hit']:.2f}",
        "labels": plat["km_labels"]["clauses"] + plat["km_labels"]["matters"],
    }
    tpl = (root / "docs/README.template.md").read_text()
    for k, v in vals.items():
        tpl = tpl.replace("{{" + k + "}}", str(v))
    (root / "README.md").write_text(tpl)
