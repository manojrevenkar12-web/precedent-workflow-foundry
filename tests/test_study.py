import copy

from pwf.sim.run import run_year
from pwf.study.claims import evaluate


def small(world):
    w = copy.deepcopy(world)
    w["firms_per_year"], w["matters_per_firm"], w["users_sampled"] = 2, [20, 25], 40
    w["eval_queries"] = {"precedent": 30, "rfp": 8, "intake": 10}
    return w


def test_year_is_reproducible_and_designs_meet_the_same_firms(world, platform):
    a, ma = run_year(small(world), platform, 4242)
    b, _ = run_year(small(world), platform, 4242)
    assert a == b
    assert {f["firm"] for f in a["foundry"]["firms"]} == {f["firm"] for f in a["bespoke"]["firms"]}


def test_identity_and_adapter_effects_show_up(world, platform):
    out, meas = run_year(small(world), platform, 4243)
    assert out["foundry"]["exposed_per_10k"] == 0
    assert all(f["adapters"]["learned"]["precedent_service"]["exposed"] > 0.5 for f in meas["firms"])
    assert out["foundry"]["engineer_days"] < out["bespoke"]["engineer_days"]


def test_claims_evaluator():
    ev = evaluate({"a": {"x": 2.0, "y": 1.0}}, [{"id": "c", "text": "t", "checks": [{"path": "a.x", "op": ">=", "ref": "a.y", "factor": 2}]}])
    assert ev[0]["holds"]
