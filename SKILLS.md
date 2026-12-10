# SKILLS.md

## Onboard a new firm

Get 40 clauses and 12 matters labelled by a KM lawyer (half the clauses from the know-how bank), plus 40 labelled
precedent searches. Build the adapter with `adapter.learned`; check `GET /v1/adapter` shows the executed-document, KM
precedent and consent fields. Run the labelled searches in both retrieval modes and keep the better one.

## Add a DMS

Add its field names to `configs/world.yml` under `dms`. Nothing in `workflows/` changes; if a test needs a change
there, the workflow was naming a firm's field.

## Add a workflow

Write it in `src/pwf/workflows/core.py` over `(Workspace, Adapter)`, expose it as an MCP tool in `src/pwf/mcp.py` and a
route in the service, and add the access test: it never returns what the asker may not read.

## Ship a model release to a firm

Score the release on the firm's eval set; ship only if it is not measurably worse for that firm. A release can help
English firms and hurt German ones.

## Review stale precedents

`GET /v1/curation` lists KM precedents whose cap differs from what the firm signs in most executed documents of the same
type and side. A KM lawyer decides; the agent never edits the know-how bank.

## Run the held-out years

Only once: `pwf lock`, commit the lock, `pwf heldout`, write `docs/HELDOUT_LOG.md`, `pwf readme && pwf export`, commit.
