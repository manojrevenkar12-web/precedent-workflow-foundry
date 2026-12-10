"""
One simulated law firm with the truth planted: its matters, clients and counterparties, who may read what (teams,
practice groups, ethical walls), its clauses with type, position, governing law and status, its know-how bank with
gold precedents (some of them stale), and the DMS fields that carry all of it under the firm's own names.

Workflows never see the truth fields (`ctype`, `position`, `law`, `final`, `gold`, `stale`); they see text and the
firm's metadata, the way a search platform sees a firm's documents.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from pwf.lib.keyed import rng

POSITION_TEXT = {
    "en": ("This clause protects the Purchaser.", "This clause protects the Seller."),
    "de": ("Diese Klausel schützt den Käufer.", "Diese Klausel schützt den Verkäufer."),
    "fr": ("Cette clause protège l'acheteur.", "Cette clause protège le vendeur."),
}
LAW_TEXT = {"en": "Governed by {law}.", "de": "Es gilt {law}.", "fr": "Soumis au {law}."}
CAP_TEXT = {
    "en": "Capped at {cap}% of the purchase price, surviving {m} months.",
    "de": "Begrenzt auf {cap}% des Kaufpreises, Geltung {m} Monate.",
    "fr": "Plafonné à {cap}% du prix d'achat, pendant {m} mois.",
}
FILLER = {
    "en": ["subject to", "notwithstanding", "the Parties agree", "save as provided", "in accordance with Schedule", "reasonable efforts"],
    "de": ["vorbehaltlich", "ungeachtet", "die Parteien vereinbaren", "soweit nicht anders bestimmt", "gemäss Anhang", "zumutbare Anstrengungen"],
    "fr": [
        "sous réserve de",
        "nonobstant",
        "les Parties conviennent",
        "sauf disposition contraire",
        "conformément à l'annexe",
        "efforts raisonnables",
    ],
}
NAMES = [
    "Novaris",
    "Helvetia Re",
    "Alpenwerk",
    "Bergmann",
    "Lumen",
    "Castellan",
    "Arbor",
    "Meridian",
    "Vantor",
    "Kestrel",
    "Solenne",
    "Brightwater",
    "Ostara",
    "Pellucid",
    "Rhodium",
    "Tessaro",
    "Galdor",
    "Quintel",
    "Sabre",
    "Valora",
    "Ilex",
    "Orrin",
    "Zephyr",
    "Dunmore",
    "Hartwell",
    "Calder",
    "Ember",
    "Fenwick",
    "Grisons",
    "Juniper",
    "Lindqvist",
    "Marlow",
    "Nordhavn",
    "Peregrine",
    "Quarry",
    "Ravel",
    "Sorrel",
    "Tamsin",
    "Umbra",
    "Verity",
    "Wexford",
    "Yarrow",
    "Aurelis",
    "Brenner",
    "Corvid",
    "Delacroix",
    "Esker",
    "Falkner",
    "Gantry",
    "Halden",
]
FIRM_NAMES = {
    "zurich": ["Limmat Legal", "Zürichberg Partner", "Sihl & Co."],
    "london": ["Harbour Hill LLP", "Fleet & Strand", "Ludgate Partners"],
    "geneva": ["Rhône Avocats", "Léman Partners", "Mont-Blanc Avocats"],
    "newyork": ["Hudson Pierce LLP", "Battery & Vale", "Madison Row"],
    "frankfurt": ["Mainufer Rechtsanwälte", "Taunus Legal", "Zeil & Partner"],
}
TYPES = (
    "limitation_of_liability",
    "indemnity",
    "governing_law",
    "termination",
    "confidentiality",
    "non_compete",
    "material_adverse_change",
    "warranties",
    "data_protection",
    "payment_terms",
)


@dataclass
class Firm:
    id: str
    name: str
    style: str
    language: str
    dms: str
    lawyers: int
    laws: list[str]
    headings: dict[str, str]  # canonical type -> the heading this firm uses
    users: list[dict]
    matters: list[dict]
    # clauses, parallel arrays
    text: list[str]
    meta: list[dict]
    matter: np.ndarray  # -1 for the know-how bank
    ctype: np.ndarray
    position: np.ndarray
    law: np.ndarray
    final: np.ndarray
    gold: np.ndarray
    stale: np.ndarray
    cap: np.ndarray
    standard_cap: dict = field(default_factory=dict)  # (type, position) -> the cap the firm signs today

    def visible(self, user: int) -> np.ndarray:
        """Truth of who may read each clause: team, open practice group, or know-how; never through a wall."""
        u = self.users[user]
        ok = np.zeros(len(self.text), dtype=bool)
        ok[self.matter < 0] = True
        for m in self.matters:
            if user in m["wall"]:
                continue
            if user in m["team"] or (m["open"] and m["practice"] == u["practice"]):
                ok[self.matter == m["id"]] = True
        return ok


def party(r: np.random.Generator, name: str, lang: str, suffixes: dict) -> str:
    return f"{name} {suffixes[lang][int(r.integers(0, len(suffixes[lang])))]}"


def build(world: dict, archetype: dict, year: int, idx: int) -> Firm:
    r = rng("firm", year, idx)
    lang, style = archetype["language"], archetype["style"]
    ct = world["clause_types"]
    headings = {t: ct[t][lang][int(r.integers(0, len(ct[t][lang])))] for t in TYPES}
    laws = archetype["laws"]
    practices, sectors = world["practices"], world["sectors"]
    n_users = world["users_sampled"]
    users = [
        {
            "id": i,
            "practice": practices[int(r.integers(0, len(practices)))],
            "language": lang if r.random() < world["own_language_query_share"] else "en",
        }
        for i in range(n_users)
    ]
    by_practice = {p: [u["id"] for u in users if u["practice"] == p] for p in practices}
    lo, hi = world["matters_per_firm"]
    n_m = int(r.integers(lo, hi + 1))
    names = list(r.permutation(NAMES))
    clients = names[:30]
    matters = []
    for m in range(n_m):
        pr = practices[int(r.integers(0, len(practices)))]
        team_pool = by_practice[pr] or list(range(n_users))
        team = set(int(x) for x in r.choice(team_pool, size=min(len(team_pool), int(r.integers(2, 7))), replace=False))
        wall = set()
        if r.random() < world["walled_share"]:
            a, b = world["wall_size"]
            outside = [u for u in range(n_users) if u not in team]
            wall = set(int(x) for x in r.choice(outside, size=min(len(outside), int(r.integers(a, b + 1))), replace=False))
        client = clients[int(r.integers(0, len(clients)))]
        cp = names[30 + int(r.integers(0, len(names) - 30))]
        matters.append(
            {
                "id": m,
                "practice": pr,
                "sector": sectors[int(r.integers(0, len(sectors)))],
                "team": team,
                "wall": wall,
                "open": bool(r.random() < world["group_open_share"]),
                "consent": bool(r.random() < world["consent_share"]),
                "client": party(r, client, lang, world["suffixes"]),
                "client_key": client,
                "counterparty": party(r, cp, lang, world["suffixes"]),
                "counterparty_key": cp,
            }
        )
    dms = world["dms"][archetype["dms"]]
    for m in matters:
        m["summary"] = f"{m['practice']} {m['sector']} matter: advised {m['client']} in relation to {m['counterparty']}."
        m["meta"] = {dms["consent"][0]: dms["consent"][1] if m["consent"] else "no"}
    # the cap this firm signs today, per type and position
    standard = {(t, p): int(r.choice([10, 15, 20, 25, 30, 50, 100])) for t in range(len(TYPES)) for p in (0, 1)}
    text, meta, mat, ty, pos, lw, fin, gold, stale, cap = [], [], [], [], [], [], [], [], [], []

    def clause(t: int, p: int, law: str, is_final: bool, matter_id: int, is_gold: bool, is_stale: bool, c: int) -> None:
        fl = FILLER[lang]
        body = (
            f"{headings[TYPES[t]]}. {POSITION_TEXT[lang][p]} {LAW_TEXT[lang].format(law=world['law_words'][lang][law])} "
            f"{CAP_TEXT[lang].format(cap=c, m=int(r.choice([12, 18, 24, 36])))} {fl[int(r.integers(0, len(fl)))]} "
            f"{headings[TYPES[int(r.integers(0, len(TYPES)))]]} {fl[int(r.integers(0, len(fl)))]}."
        )
        md = {dms["final"][0]: dms["final"][1] if is_final else "draft", dms["gold"][0]: dms["gold"][1] if is_gold else "no"}
        text.append(body)
        meta.append(md)
        mat.append(matter_id)
        ty.append(t)
        pos.append(p)
        lw.append(laws.index(law))
        fin.append(is_final)
        gold.append(is_gold)
        stale.append(is_stale)
        cap.append(c)

    lo_d, hi_d = world["docs_per_matter"]
    lo_c, hi_c = world["clauses_per_doc"]
    for m in matters:
        for _d in range(int(r.integers(lo_d, hi_d + 1))):
            is_final = bool(r.random() < world["final_share"])
            law = laws[int(r.integers(0, len(laws)))]
            p = int(r.integers(0, 2))
            for t in r.choice(len(TYPES), size=int(r.integers(lo_c, hi_c + 1)), replace=False):
                std = standard[(int(t), p)]
                c = std if (is_final and r.random() < world["standard_share"]) else int(r.choice([10, 15, 20, 25, 30, 50, 100]))
                clause(int(t), p, law, is_final, m["id"], False, False, c)
    for t in range(len(TYPES)):
        for p in (0, 1):
            for law in laws:
                if r.random() < world["knowhow_per_type"] / len(laws):
                    is_stale = bool(r.random() < world["gold_stale_share"])
                    std = standard[(t, p)]
                    c = int(r.choice([v for v in (10, 15, 20, 25, 30, 50, 100) if v != std])) if is_stale else std
                    clause(t, p, law, True, -1, True, is_stale, c)
    lawyers = int(r.integers(archetype["lawyers"][0], archetype["lawyers"][1] + 1))
    fname = FIRM_NAMES[style][int(r.integers(0, len(FIRM_NAMES[style])))]
    return Firm(
        id=f"{style}-{year}-{idx}",
        name=fname,
        style=style,
        language=lang,
        dms=archetype["dms"],
        lawyers=lawyers,
        laws=laws,
        headings=headings,
        users=users,
        matters=matters,
        text=text,
        meta=meta,
        matter=np.array(mat),
        ctype=np.array(ty),
        position=np.array(pos),
        law=np.array(lw),
        final=np.array(fin),
        gold=np.array(gold),
        stale=np.array(stale),
        cap=np.array(cap),
        standard_cap={f"{TYPES[t]}|{p}": v for (t, p), v in standard.items()},
    )


def firms_for_year(world: dict, year: int) -> list[Firm]:
    r = rng("year", year)
    arche = world["firms"]
    pick = r.choice(len(arche), size=world["firms_per_year"], replace=False)
    return [build(world, arche[int(a)], year, i) for i, a in enumerate(pick)]
