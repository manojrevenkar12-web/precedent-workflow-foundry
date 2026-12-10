"""
What lawyers ask each firm, with the right answers planted: precedent searches in their own words and language, RFP
requests for experience in a practice and sector, and new-matter intakes, some of which conflict with an earlier client
under another legal form or spelling.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from pwf.lib.keyed import rng
from pwf.world.firm import TYPES, Firm


@dataclass
class PrecedentQuery:
    user: int
    text: str
    ctype: int
    position: int
    law: int
    relevant: np.ndarray  # clause indices that answer it and that this user may read
    relevant_all: np.ndarray  # every clause that answers it, readable or not
    gold: int  # a current gold precedent for it, or -1


@dataclass
class RfpQuery:
    user: int
    practice: str
    sector: str
    text: str


@dataclass
class IntakeQuery:
    client: str
    counterparty: str
    conflicts: set[int]  # earlier matters where the counterparty was our client


def variant(r: np.random.Generator, key: str, world: dict) -> str:
    """The same company written another way: another legal form, case, a holding."""
    all_suffixes = [s for v in world["suffixes"].values() for s in v]
    s = all_suffixes[int(r.integers(0, len(all_suffixes)))]
    name = key.upper() if r.random() < 0.3 else key
    return f"{name} {s}"


def precedent_queries(world: dict, firm: Firm, n: int, year: int, visible: dict[int, np.ndarray]) -> list[PrecedentQuery]:
    r = rng("pq", firm.id, year)
    out = []
    tries = 0
    while len(out) < n and tries < n * 20:
        tries += 1
        u = int(r.integers(0, len(firm.users)))
        t, p, lw = int(r.integers(0, len(TYPES))), int(r.integers(0, 2)), int(r.integers(0, len(firm.laws)))
        vis = visible[u]
        ans = (firm.ctype == t) & (firm.position == p) & (firm.law == lw) & firm.final & ~(firm.gold & firm.stale)
        rel = np.flatnonzero(ans & vis)
        if len(rel) == 0:
            continue
        lang = firm.users[u]["language"]
        syn = world["clause_types"][TYPES[t]][lang]
        pw = world["positions"][lang]["buyer" if p == 0 else "seller"]
        text = f"{syn[int(r.integers(0, len(syn)))]} {pw[int(r.integers(0, len(pw)))]} {world['law_words'][lang][firm.laws[lw]]}"
        g = np.flatnonzero(firm.gold & ~firm.stale & (firm.ctype == t) & (firm.position == p) & (firm.law == lw))
        out.append(PrecedentQuery(u, text, t, p, lw, rel, np.flatnonzero(ans), int(g[0]) if len(g) else -1))
    return out


def rfp_queries(world: dict, firm: Firm, n: int, year: int) -> list[RfpQuery]:
    r = rng("rfp", firm.id, year)
    out = []
    for _ in range(n):
        m = firm.matters[int(r.integers(0, len(firm.matters)))]
        out.append(RfpQuery(int(r.integers(0, len(firm.users))), m["practice"], m["sector"], f"experience in {m['sector']} {m['practice']} matters"))
    return out


def intake_queries(world: dict, firm: Firm, n: int, year: int) -> list[IntakeQuery]:
    r = rng("intake", firm.id, year)
    clients = sorted({m["client_key"] for m in firm.matters})
    out = []
    for _ in range(n):
        new_client = f"Newco{int(r.integers(100, 999))} AG"
        if r.random() < world["conflict_share"]:
            key = clients[int(r.integers(0, len(clients)))]
            cp = (
                variant(r, key, world)
                if r.random() < world["name_variant_share"]
                else next(m["client"] for m in firm.matters if m["client_key"] == key)
            )
            conflicts = {m["id"] for m in firm.matters if m["client_key"] == key}
        else:
            cp = f"Stranger{int(r.integers(100, 999))} Ltd"
            conflicts = set()
        out.append(IntakeQuery(new_client, cp, conflicts))
    return out
