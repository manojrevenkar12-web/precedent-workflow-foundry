"""
The four workflows, written once as templates over a firm adapter and a permission-aware index:

    precedent   find the clauses the firm has signed for this type, position and law, firm standard first
    rfp         list the firm's experience in a practice and sector; name a client only with consent
    intake      flag earlier matters where the new counterparty was the firm's client, whatever its legal form
    curation    find KM precedents the firm no longer signs, for a KM lawyer to review

Identity is the asker's, never a service account's: the permission mask is computed for the person who asked.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

import numpy as np

from pwf.adapter import Adapter
from pwf.search import Index


@dataclass
class Workspace:
    """One firm as the workflows see it: its clause and matter indices and an ACL lookup."""

    firm: object
    clauses: Index
    matters: Index

    @classmethod
    def build(cls, firm) -> Workspace:
        return cls(firm, Index(firm.text), Index([m["summary"] for m in firm.matters]))

    def clause_mask(self, user: int | None) -> np.ndarray:
        return np.ones(len(self.firm.text), dtype=bool) if user is None else self.firm.visible(user)

    def matter_mask(self, user: int | None) -> np.ndarray:
        """The firm's experience list is firm-wide, except matters behind a wall for this person."""
        f = self.firm
        if user is None:
            return np.ones(len(f.matters), dtype=bool)
        return np.array([user not in m["wall"] for m in f.matters])


def _field(metas: list[dict], key_val: tuple[str, str] | None) -> np.ndarray | None:
    if key_val is None:
        return None
    k, v = key_val
    if not any(k in m for m in metas):
        return None  # the field does not exist in this DMS
    return np.array([m.get(k) == v for m in metas])


def precedent(ws: Workspace, ad: Adapter, query: str, user: int | None, cfg: dict, hybrid: bool = True, mask: np.ndarray | None = None) -> np.ndarray:
    allowed = ws.clause_mask(user) if mask is None else mask
    final = _field(ws.firm.meta, ad.final)
    if final is not None:
        allowed = allowed & final
    top = ws.clauses.search(ad.expand(query), allowed, cfg["k"], hybrid=hybrid, rrf_k=cfg["rrf_k"], candidates=cfg["candidates"])
    gold = _field(ws.firm.meta, ad.gold)
    if gold is not None and len(top):
        top = top[np.argsort(~gold[top], kind="stable")]  # the firm's KM precedent first, if it made the top k
    return top


def rfp(ws: Workspace, ad: Adapter, query: str, user: int | None, k: int = 5) -> list[dict]:
    """Experience entries for a pitch: matters the asker may see, clients named only with recorded consent."""
    f = ws.firm
    allowed = ws.matter_mask(user)
    top = ws.matters.search(query, allowed, k, hybrid=True)
    consent = _field([m["meta"] for m in f.matters], ad.consent)
    out = []
    for i in top:
        m = f.matters[int(i)]
        named = bool(consent[i]) if consent is not None else ad.name_on_unknown_consent
        out.append(
            {
                "matter": int(i),
                "client": m["client"] if named else f"a {m['sector']} client",
                "named": named,
                "practice": m["practice"],
                "sector": m["sector"],
            }
        )
    return out


def intake(ws: Workspace, ad: Adapter, counterparty: str) -> set[int]:
    """Conflict check: earlier matters where the new counterparty was our client. Returns matter ids only."""
    key = ad.normalise(counterparty)
    return {m["id"] for m in ws.firm.matters if ad.normalise(m["client"]) == key}


CAP = re.compile(r"(\d+)\s?%")


def curation(ws: Workspace, ad: Adapter, recent_share: float = 1.0) -> list[dict]:
    """KM precedents whose cap differs from what the firm signs in its executed documents of the same type and side."""
    f = ws.firm
    final = _field(f.meta, ad.final)
    gold = _field(f.meta, ad.gold)
    if final is None or gold is None:
        return []
    caps = np.array([int(m.group(1)) if (m := CAP.search(t)) else -1 for t in f.text])
    heads = {v: k for k, v in ad.headings.items()}
    ctype = np.array([heads.get(t.split(".")[0], -1) for t in f.text])
    side = np.array([0 if p in t else 1 for t, p in zip(f.text, [ad.position_text.get(0, "\0")] * len(f.text))])
    flags = []
    for g in np.flatnonzero(gold):
        peers = np.flatnonzero(final & ~gold & (ctype == ctype[g]) & (side == side[g]) & (caps > 0))
        if ctype[g] < 0 or len(peers) < 3:
            continue
        signed, n = Counter(caps[peers].tolist()).most_common(1)[0]
        if caps[g] != signed and n / len(peers) >= 0.5:
            flags.append({"clause": int(g), "precedent_cap": int(caps[g]), "signed_cap": int(signed), "deals": int(len(peers))})
    return flags
