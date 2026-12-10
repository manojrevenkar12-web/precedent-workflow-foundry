# AGENTS.md

How to work in this repository. Read this before changing anything.

## Fast feedback

```bash
pip install -c constraints.txt -e ".[dev]"
ruff check src tests && pytest -q      # about 3 s
pwf dev && pwf claims                  # about 45 s: seven designs on 10 simulated years
pwf readme && pwf export
```

## Invariants

1. **Search as the asker.** Every workflow computes the permission mask for the person who asked and applies it before
   ranking. No service account, no post-filtering, no counts or facets over what they may not read.
2. **Identity comes from the session.** The REST service reads `X-User` from the SSO proxy; MCP tools take no user
   argument and refuse unexpected ones. "Not found" and "not yours" return the same answer.
3. **Workflows never name a firm's fields.** Everything firm-specific (DMS fields, headings, vocabulary, legal forms)
   lives in the adapter. When the adapter does not know a field, the safe default holds: do not name a client.
4. **Per-firm evals decide.** Retrieval mode and model releases are chosen on the firm's own labelled set, not globally.
5. **Same luck for every design.** Firms, questions and model releases come from keyed randomness (`lib/keyed.py`);
   designs differ only by design.
6. **Settings in config; reports generated; held-out once.** No magic numbers in code; never edit README.md, charts or
   dashboard data by hand; `configs/claims.yml` is not edited after `pwf lock`.

## Conventions

- Python 3.11+, numpy and PyYAML in the core; FastAPI and prometheus-client for the service.
- A new workflow is a function over `(Workspace, Adapter, ...)` with a test that it never returns what the asker may not read.
- A decision that changes how workflows are built gets an ADR in `docs/adr/`.
