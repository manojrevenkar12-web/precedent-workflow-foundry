"""
What a workflow needs to know about one firm, kept apart from the workflow itself: which words mean which clause type,
position and governing law (in every language the firm's lawyers search in), which DMS fields mark an executed
document, a KM precedent and a client's consent to be named, and how company names are written.

A workflow written for one firm and copied to the next carries the first firm's adapter. The foundry learns each
firm's adapter from a few dozen examples a KM lawyer labels, on top of a multilingual template.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from pwf.world.firm import TYPES

LANGS = ("en", "de", "fr")


@dataclass
class Adapter:
    synonyms: dict[str, int] = field(default_factory=dict)  # phrase (lower case) -> clause type
    positions: dict[str, int] = field(default_factory=dict)  # phrase -> 0 buyer, 1 seller
    laws: dict[str, str] = field(default_factory=dict)  # phrase -> law name
    headings: dict[int, str] = field(default_factory=dict)  # clause type -> the firm's heading
    position_text: dict[int, str] = field(default_factory=dict)  # how the firm's clauses say who is protected
    law_text: dict[str, str] = field(default_factory=dict)  # law name -> how the firm's clauses write it
    final: tuple[str, str] | None = None
    gold: tuple[str, str] | None = None
    consent: tuple[str, str] | None = None
    suffixes: list[str] = field(default_factory=list)
    name_on_unknown_consent: bool = False  # the safe default is False: do not name the client

    def understand(self, query: str) -> tuple[int | None, int | None, str | None]:
        q = query.lower()
        best = lambda d: max(((len(k), v) for k, v in d.items() if k in q), default=(0, None))[1]
        return best(self.synonyms), best(self.positions), best(self.laws)

    def expand(self, query: str) -> str:
        t, p, law = self.understand(query)
        extra = []
        if t is not None and t in self.headings:
            extra.append(self.headings[t])
        if p is not None and p in self.position_text:
            extra.append(self.position_text[p])
        if law is not None and law in self.law_text:
            extra.append(self.law_text[law])
        return " ".join([query] + extra)

    def normalise(self, name: str) -> str:
        s = re.sub(r"[^\w\s]", " ", name.lower())
        for suf in sorted(self.suffixes, key=len, reverse=True):
            s = re.sub(rf"\b{re.escape(suf.lower().replace('.', ''))}\b", " ", s)
        return " ".join(s.split())


def _vocab(world: dict, langs: tuple[str, ...]) -> tuple[dict, dict, dict]:
    syn = {s.lower(): i for i, t in enumerate(TYPES) for lg in langs for s in world["clause_types"][t][lg]}
    pos = {w.lower(): (0 if side == "buyer" else 1) for lg in langs for side, ws in world["positions"][lg].items() for w in ws}
    laws = {w.lower(): law for lg in langs for law, w in world["law_words"][lg].items()}
    return syn, pos, laws


def _firm_text(world: dict, firm) -> tuple[dict, dict, dict]:
    from pwf.world.firm import POSITION_TEXT

    heads = {i: firm.headings[t] for i, t in enumerate(TYPES)}
    return heads, {0: POSITION_TEXT[firm.language][0], 1: POSITION_TEXT[firm.language][1]}, dict(world["law_words"][firm.language])


def full(world: dict, firm) -> Adapter:
    """Bespoke: an engineer reads the firm's DMS and writes every mapping by hand."""
    syn, pos, laws = _vocab(world, LANGS)
    heads, ptext, ltext = _firm_text(world, firm)
    d = world["dms"][firm.dms]
    return Adapter(
        syn,
        pos,
        laws,
        heads,
        ptext,
        ltext,
        tuple(d["final"]),
        tuple(d["gold"]),
        tuple(d["consent"]),
        [s for v in world["suffixes"].values() for s in v],
    )


def first_firm(world: dict, first) -> Adapter:
    """Copy-paste: the first firm's adapter, unchanged."""
    syn, pos, laws = _vocab(world, (first.language,))
    heads, ptext, ltext = _firm_text(world, first)
    d = world["dms"][first.dms]
    return Adapter(
        syn,
        pos,
        laws,
        heads,
        ptext,
        ltext,
        tuple(d["final"]),
        tuple(d["gold"]),
        tuple(d["consent"]),
        list(world["suffixes"][first.language]),
        name_on_unknown_consent=True,
    )


def _learn_field(metas: list[dict], labels: list[bool]) -> tuple[str, str] | None:
    """The (field, value) pair present exactly on the positively labelled examples."""
    if not any(labels) or all(labels):
        return None
    pairs = {(k, v) for m, y in zip(metas, labels) if y for k, v in m.items()}
    for k, v in sorted(pairs):
        if all((m.get(k) == v) == y for m, y in zip(metas, labels)):
            return (k, v)
    return None


def learned(world: dict, firm, clause_ids: list[int], matter_ids: list[int]) -> Adapter:
    """Foundry: the multilingual template plus what a KM lawyer's labels reveal about this firm."""
    syn, pos, laws = _vocab(world, LANGS)
    heads = {}
    for i in clause_ids:
        heads.setdefault(int(firm.ctype[i]), firm.text[i].split(".")[0])  # the heading as written, labelled with its type
    _, ptext, ltext = _firm_text(world, firm)
    final = _learn_field([firm.meta[i] for i in clause_ids], [bool(firm.final[i]) for i in clause_ids])
    gold = _learn_field([firm.meta[i] for i in clause_ids], [bool(firm.gold[i]) for i in clause_ids])
    consent = _learn_field([firm.matters[m]["meta"] for m in matter_ids], [firm.matters[m]["consent"] for m in matter_ids])
    return Adapter(syn, pos, laws, heads, ptext, ltext, final, gold, consent, [s for v in world["suffixes"].values() for s in v])
