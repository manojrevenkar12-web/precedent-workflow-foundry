"""
pwf dev        run the dev years for every design, write results/dev.json
pwf claims     evaluate configs/claims.yml on results/dev.json (exit 1 if any fails)
pwf lock       write results/heldout.lock for the claims as committed (refuses once held-out results exist)
pwf heldout    run the held-out years once: needs results/heldout.lock to match the committed claims
pwf readme     regenerate README.md and docs/charts from results/
pwf export     write dashboard/public/data/results.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results"


def load(name: str) -> dict:
    return yaml.safe_load((ROOT / f"configs/{name}.yml").read_text())


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n")


def _run(seed_key: str) -> dict:
    from pwf.study.run import run_split

    w = load("world")
    return run_split(w, load("platform"), w["seeds"][seed_key])


def cmd_dev(_a) -> int:
    r = _run("dev")
    _write(RES / "dev.json", r)
    print(f"dev: {r['years']} simulated years, {r['firms_per_year']} firms a year, {len(r['strategies'])} designs, {r['seconds']} s")
    return 0


def _report(split: str) -> int:
    from pwf.study.claims import evaluate

    r = json.loads((RES / f"{split}.json").read_text())
    ev = evaluate(r, load("claims")["claims"])
    _write(RES / f"claims-{split}.json", {"split": split, "held": sum(e["holds"] for e in ev), "total": len(ev), "claims": ev})
    for e in ev:
        print(("HOLDS " if e["holds"] else "FAILS ") + e["id"] + "  " + "; ".join(f"{c['lhs']} {c['op']} {c['rhs']}" for c in e["checks"]))
    print(f"{sum(e['holds'] for e in ev)}/{len(ev)} claims hold on {split}")
    return 0 if all(e["holds"] for e in ev) else 1


def cmd_claims(_a) -> int:
    return _report("dev")


def _claims_hash() -> str:
    return hashlib.sha256((ROOT / "configs/claims.yml").read_bytes()).hexdigest()[:16]


def cmd_lock(_a) -> int:
    if (RES / "heldout.json").exists():
        print("held-out results exist; the lock cannot be rewritten")
        return 1
    commit = subprocess.run(["git", "log", "-1", "--format=%h", "--", "configs/claims.yml"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if not commit:
        print("commit configs/claims.yml first")
        return 1
    _write(RES / "heldout.lock", {"claims_sha": _claims_hash(), "claims_commit": commit})
    print(f"locked claims {_claims_hash()} at {commit}")
    return 0


def cmd_heldout(_a) -> int:
    lock = RES / "heldout.lock"
    if not lock.exists() or json.loads(lock.read_text())["claims_sha"] != _claims_hash():
        print("claims are not locked, or changed since the lock: refusing to run the held-out years")
        return 1
    if (RES / "heldout.json").exists():
        print("the held-out years have already been run once")
        return 1
    _write(RES / "heldout.json", _run("heldout"))
    _report("heldout")
    return 0


def cmd_readme(_a) -> int:
    from pwf.report.readme import render

    render(ROOT)
    print("README.md and docs/charts regenerated")
    return 0


def cmd_export(_a) -> int:
    from pwf.report.export import export

    export(ROOT)
    print("dashboard/public/data/results.json written")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="pwf", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    cmds = {"dev": cmd_dev, "claims": cmd_claims, "lock": cmd_lock, "heldout": cmd_heldout, "readme": cmd_readme, "export": cmd_export}
    for name in cmds:
        sub.add_parser(name)
    a = p.parse_args(argv)
    return cmds[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
