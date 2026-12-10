import json

from fastapi.testclient import TestClient

from pwf.service.app import FIRM, app

client = TestClient(app)


def call(user, method, params=None, rid=1):
    return client.post("/mcp", headers={"X-User": str(user)}, json={"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}}).json()


def walled_pair():
    for m in FIRM.matters:
        if m["wall"]:
            clause = next(i for i in range(len(FIRM.text)) if FIRM.matter[i] == m["id"])
            return min(m["wall"]), clause
    raise AssertionError("demo firm has no wall")


def test_tools_list_and_search_respect_access():
    assert {t["name"] for t in call(0, "tools/list")["result"]["tools"]} == {"search_precedents", "get_clause", "check_conflicts"}
    res = call(5, "tools/call", {"name": "search_precedents", "arguments": {"query": "Haftungsbeschränkung käuferfreundlich Schweizer Recht"}})
    ids = [r["id"] for r in json.loads(res["result"]["content"][0]["text"])]
    assert ids and FIRM.visible(5)[ids].all()


def test_an_agent_cannot_pass_another_identity():
    res = call(5, "tools/call", {"name": "search_precedents", "arguments": {"query": "Kündigung", "user": 0}})
    assert res["error"]["code"] == -32602


def test_walled_clause_reads_as_not_found():
    user, clause = walled_pair()
    walled = call(user, "tools/call", {"name": "get_clause", "arguments": {"id": clause}})
    missing = call(user, "tools/call", {"name": "get_clause", "arguments": {"id": 10**6}})
    assert walled["result"]["isError"] and walled["result"]["content"] == missing["result"]["content"]


def test_rest_needs_an_identity_and_serves_workflows():
    assert client.post("/v1/precedents", json={"query": "Kündigung"}).status_code == 401
    r = client.post("/v1/precedents", headers={"X-User": "3"}, json={"query": "Kündigung verkäuferfreundlich deutsches Recht"}).json()
    assert r["results"]
    m = FIRM.matters[0]
    assert 0 in client.post("/v1/intake", headers={"X-User": "3"}, json={"counterparty": f"{m['client_key']} Ltd"}).json()["conflicting_matters"]
    assert client.get("/v1/curation", headers={"X-User": "3"}).json()["flags"]
    assert client.get("/v1/adapter").json()["final"]
    assert "pwf_workflow_calls_total" in client.get("/metrics").text
    assert call(0, "nope")["error"]["code"] == -32601
