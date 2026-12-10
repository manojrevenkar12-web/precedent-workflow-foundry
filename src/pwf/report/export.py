"""Write the dashboard's data file: results, the first simulated year firm by firm, and a live demo firm's sample answers."""
from __future__ import annotations

import json
from pathlib import Path

from pwf.report.readme import LEAD, NAMES, ORDER, SHORT


def export(root: Path) -> None:
    res = root / "results"
    split = "heldout" if (res / "heldout.json").exists() else "dev"
    r = json.loads((res / f"{split}.json").read_text())
    cl = json.loads((res / f"claims-{split}.json").read_text()) if (res / f"claims-{split}.json").exists() else None
    ex = r["example"]
    firms = []
    for i, m in enumerate(ex["measured"]):
        firms.append({"name": m["name"], "language": m["language"], "dms": m["dms"], "lawyers": m["lawyers"], "clauses": m["clauses"],
                      "matters": m["matters"], "designs": {s: ex[s][i] for s in ORDER},
                      "adapters": {k: {"chosen": a["chosen"], "dev": a["dev"], "learned_fields": a["learned_fields"],
                                       "curation": a["curation"], "rfp": a["rfp"], "intake": a["intake"],
                                       "service_exposed": a["precedent_service"]["exposed"]} for k, a in m["adapters"].items()}})
    data = {"split": split, "names": NAMES, "short": SHORT, "order": ORDER, "lead": LEAD,
            "results": {k: v for k, v in r.items() if k != "example"}, "firms": firms, "claims": cl}
    out = root / "dashboard/public/data/results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
