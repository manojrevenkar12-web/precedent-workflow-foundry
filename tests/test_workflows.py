import numpy as np

from pwf import adapter as A
from pwf.workflows.core import Workspace, curation, intake, precedent, rfp


def test_precedent_never_returns_what_the_asker_may_not_read(zurich, zws, zad, platform):
    for u in range(0, len(zurich.users), 7):
        vis = zurich.visible(u)
        top = precedent(zws, zad, "Haftungsbeschränkung käuferfreundlich Schweizer Recht", u, platform["search"])
        assert len(top) and vis[top].all()


def test_precedent_returns_executed_clauses_with_the_km_precedent_first(zurich, zws, zad, platform):
    top = precedent(zws, zad, "liability cap buyer-friendly Swiss law", 0, platform["search"])
    assert zurich.final[top].all()
    if zurich.gold[top].any():
        assert zurich.gold[top[0]]


def test_rfp_names_clients_only_with_consent(zurich, zws, zad):
    for q in ("experience in pharma M&A matters", "banking Banking & Finance", "technology Disputes"):
        for e in rfp(zws, zad, q, 3):
            assert e["named"] == zurich.matters[e["matter"]]["consent"]
            assert 3 not in zurich.matters[e["matter"]]["wall"]


def test_copied_adapter_names_clients_without_consent(world, geneva, zurich):
    ws = Workspace.build(geneva)
    out = [
        e
        for q in ("pharma M&A", "banking Disputes", "energy Employment", "technology IP & Technology")
        for e in rfp(ws, A.first_firm(world, zurich), q, 0)
    ]
    assert any(e["named"] and not geneva.matters[e["matter"]]["consent"] for e in out)


def test_intake_finds_a_client_under_another_legal_form(zws, zad, zurich):
    m = zurich.matters[0]
    assert m["id"] in intake(zws, zad, f"{m['client_key'].upper()} Holding SA")
    assert intake(zws, zad, "Nobody Ltd") == set()


def test_curation_flags_stale_precedents(zurich, zws, zad):
    flags = {f["clause"] for f in curation(zws, zad)}
    stale = set(np.flatnonzero(zurich.gold & zurich.stale).tolist())
    assert flags and len(flags & stale) / len(flags) >= 0.9
