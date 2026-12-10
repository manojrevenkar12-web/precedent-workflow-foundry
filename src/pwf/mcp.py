"""
The workflows as an MCP server (JSON-RPC 2.0, the `tools/list` and `tools/call` methods), so Claude, Copilot or any
MCP client can call them. The caller's identity comes from the authenticated session, never from tool arguments: an
agent cannot widen what it sees by passing another user's id.
"""

from __future__ import annotations

import numpy as np

from pwf.workflows.core import Workspace, intake, precedent

TOOLS = [
    {
        "name": "search_precedents",
        "description": "Find clauses the firm has signed, firm standard first. Results respect the caller's access.",
        "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"], "additionalProperties": False},
    },
    {
        "name": "get_clause",
        "description": "Read one clause by id, if the caller may read it.",
        "inputSchema": {"type": "object", "properties": {"id": {"type": "integer"}}, "required": ["id"], "additionalProperties": False},
    },
    {
        "name": "check_conflicts",
        "description": "Earlier matters where a party was the firm's client. Returns matter ids only.",
        "inputSchema": {"type": "object", "properties": {"party": {"type": "string"}}, "required": ["party"], "additionalProperties": False},
    },
]


class McpServer:
    def __init__(self, ws: Workspace, adapter, search_cfg: dict) -> None:
        self.ws, self.ad, self.cfg = ws, adapter, search_cfg

    def _err(self, rid, code: int, msg: str) -> dict:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": msg}}

    def _text(self, rid, payload, is_error: bool = False) -> dict:
        import json

        return {
            "jsonrpc": "2.0",
            "id": rid,
            "result": {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}], "isError": is_error},
        }

    def handle(self, req: dict, user: int) -> dict:
        rid, method = req.get("id"), req.get("method")
        if req.get("jsonrpc") != "2.0" or not isinstance(method, str):
            return self._err(rid, -32600, "invalid request")
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {
                    "protocolVersion": "2025-06-18",
                    "serverInfo": {"name": "precedent-workflow-foundry", "version": "1.0.0"},
                    "capabilities": {"tools": {}},
                },
            }
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
        if method != "tools/call":
            return self._err(rid, -32601, f"unknown method {method}")
        p = req.get("params") or {}
        name, args = p.get("name"), p.get("arguments") or {}
        tool = next((t for t in TOOLS if t["name"] == name), None)
        if tool is None:
            return self._err(rid, -32602, f"unknown tool {name}")
        extra = set(args) - set(tool["inputSchema"]["properties"])
        if extra:
            return self._err(rid, -32602, f"unexpected arguments: {sorted(extra)}")  # e.g. an agent passing 'user'
        f = self.ws.firm
        if name == "search_precedents":
            if not isinstance(args.get("query"), str):
                return self._err(rid, -32602, "query must be a string")
            top = precedent(self.ws, self.ad, args["query"], user, self.cfg)
            return self._text(rid, [{"id": int(i), "matter": int(f.matter[i]), "text": f.text[i]} for i in top])
        if name == "get_clause":
            i = args.get("id")
            if not isinstance(i, int) or not 0 <= i < len(f.text) or not bool(self.ws.clause_mask(user)[i]):
                return self._text(rid, {"error": "not found"}, is_error=True)  # the same answer for "missing" and "not yours"
            return self._text(rid, {"id": i, "text": f.text[i]})
        party = args.get("party")
        if not isinstance(party, str):
            return self._err(rid, -32602, "party must be a string")
        return self._text(rid, {"matters": sorted(intake(self.ws, self.ad, party))})


def visible_ids(ws: Workspace, user: int) -> np.ndarray:
    return np.flatnonzero(ws.clause_mask(user))
