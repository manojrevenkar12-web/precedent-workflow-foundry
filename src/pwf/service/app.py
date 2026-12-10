"""
The workflows as a service for one firm. The caller is identified by the X-User header, which the firm's SSO proxy sets;
every search runs with that person's access.

  POST /v1/precedents          {query} -> clauses, firm standard first
  POST /v1/rfp                 {query} -> experience entries, clients named only with consent
  POST /v1/intake              {counterparty} -> earlier matters where it was our client
  GET  /v1/curation            KM precedents the firm no longer signs
  GET  /v1/adapter             what the adapter learned about this firm
  POST /mcp                    the same workflows as MCP tools (JSON-RPC 2.0)
  GET  /healthz, /metrics

It serves one demo firm generated from the same world as the study, with its adapter learned from KM labels.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from fastapi import FastAPI, Header, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

from pwf import adapter as A
from pwf.mcp import McpServer
from pwf.sim.run import km_labels
from pwf.workflows.core import Workspace, curation, intake, precedent, rfp
from pwf.world.firm import build

ROOT = Path(os.environ.get("PWF_ROOT", Path(__file__).resolve().parents[3]))
WORLD = yaml.safe_load((ROOT / "configs/world.yml").read_text())
PLATFORM = yaml.safe_load((ROOT / "configs/platform.yml").read_text())
ARCHETYPE = os.environ.get("PWF_FIRM", "zurich")

FIRM = build(WORLD, next(a for a in WORLD["firms"] if a["style"] == ARCHETYPE), 1, 0)
WS = Workspace.build(FIRM)
_c, _m = km_labels(FIRM, PLATFORM["km_labels"]["clauses"], PLATFORM["km_labels"]["matters"])
ADAPTER = A.learned(WORLD, FIRM, _c, _m)
MCP = McpServer(WS, ADAPTER, PLATFORM["search"])

app = FastAPI(title="precedent-workflow-foundry", version="1.0.0")
CALLS = Counter("pwf_workflow_calls_total", "Workflow calls", ["workflow"])
DENIED = Counter("pwf_denied_total", "Requests refused", ["reason"])
LATENCY = Histogram("pwf_workflow_seconds", "Workflow latency", ["workflow"])


def who(x_user: str | None) -> int:
    if x_user is None or not x_user.isdigit() or not 0 <= int(x_user) < len(FIRM.users):
        DENIED.labels("no_identity").inc()
        raise HTTPException(401, "X-User must name a user of this firm")
    return int(x_user)


class Query(BaseModel):
    query: str = Field(min_length=2, max_length=500)


class Party(BaseModel):
    counterparty: str = Field(min_length=2, max_length=200)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "firm": FIRM.name, "clauses": len(FIRM.text), "matters": len(FIRM.matters)}


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/v1/adapter")
def adapter() -> dict:
    return {
        "firm": FIRM.name,
        "language": FIRM.language,
        "dms": FIRM.dms,
        "final": ADAPTER.final,
        "gold": ADAPTER.gold,
        "consent": ADAPTER.consent,
        "headings_learned": len(ADAPTER.headings),
        "suffixes": len(ADAPTER.suffixes),
    }


@app.post("/v1/precedents")
def precedents(body: Query, x_user: str | None = Header(default=None)) -> dict:
    u = who(x_user)
    with LATENCY.labels("precedent").time():
        top = precedent(WS, ADAPTER, body.query, u, PLATFORM["search"])
    CALLS.labels("precedent").inc()
    return {
        "results": [
            {
                "id": int(i),
                "matter": int(FIRM.matter[i]),
                "text": FIRM.text[i],
                "km_precedent": bool(FIRM.meta[i].get(ADAPTER.gold[0]) == ADAPTER.gold[1]) if ADAPTER.gold else False,
            }
            for i in top
        ]
    }


@app.post("/v1/rfp")
def rfp_entries(body: Query, x_user: str | None = Header(default=None)) -> dict:
    u = who(x_user)
    CALLS.labels("rfp").inc()
    return {"entries": rfp(WS, ADAPTER, body.query, u)}


@app.post("/v1/intake")
def conflicts(body: Party, x_user: str | None = Header(default=None)) -> dict:
    who(x_user)
    CALLS.labels("intake").inc()
    return {"conflicting_matters": sorted(intake(WS, ADAPTER, body.counterparty))}


@app.get("/v1/curation")
def stale(x_user: str | None = Header(default=None)) -> dict:
    who(x_user)
    CALLS.labels("curation").inc()
    return {"flags": curation(WS, ADAPTER)}


@app.post("/mcp")
def mcp(req: dict, x_user: str | None = Header(default=None)) -> dict:
    u = who(x_user)
    CALLS.labels("mcp").inc()
    return MCP.handle(req, u)
