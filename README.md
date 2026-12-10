# precedent-workflow-foundry

**Customer AI workflows on a law firm's own knowledge, built once and fitted to each firm.** Every firm can license the
same models; what differs is decades of executed documents, precedents and matter history, kept in iManage,
NetDocuments or SharePoint under the firm's own field names, in German, English or French, behind team access and
ethical walls. An applied AI engineer who builds a workflow for one firm and then the next faces the same choice every
time: build it again, or copy it and hope. This repository is the third way, and the evidence of what it is worth:

- **Workflows as templates, firms as adapters.** Four workflows are written once over a firm adapter
  ([src/pwf/workflows/core.py](src/pwf/workflows/core.py)):
  - *precedent*: the clauses the firm has signed for a type, side and governing law, its KM precedent first;
  - *RFP*: the firm's experience in a practice and sector, naming a client only with recorded consent;
  - *intake*: earlier matters where the new counterparty was the firm's client, whatever its legal form;
  - *curation*: KM precedents the firm no longer signs, for a KM lawyer to review.
- **The adapter is learned, not hand-written.** From 52 examples a KM lawyer labels, the adapter learns which DMS
  field marks an executed document, a KM precedent and a client's consent, and how the firm heads its clauses; a
  multilingual template supplies the clause, position and governing-law vocabulary in German, English and French
  ([src/pwf/adapter.py](src/pwf/adapter.py)).
- **Search as the asker.** BM25 and a dense score fused by reciprocal rank, with the asker's access applied before
  ranking, so nothing they may not read is ranked, counted or returned ([src/pwf/search.py](src/pwf/search.py)).
- **Per-firm evals decide.** A 40-query labelled set picks BM25 or hybrid retrieval for each firm, and every model
  release is scored on each firm's eval before that firm gets it.
- **MCP server and API.** The workflows are MCP tools (`search_precedents`, `get_clause`, `check_conflicts`) for Claude,
  Copilot or any MCP client; the caller's identity comes from the session, and a tool call that passes a user id is
  refused ([src/pwf/mcp.py](src/pwf/mcp.py)). The same workflows are a FastAPI service with Prometheus metrics.

![Firms](docs/screens/firms.png)

## Is it worth it? Seven ways to run the same year

Each simulated year, 4 firms sign: different languages, DMS, field names, sizes (200 to 1,500 lawyers), clause
headings and governing laws; about 2,000 clauses and 50 to 80 matters each, with teams, open practice groups and
ethical walls. Lawyers ask in their own words, a quarter of them in English at German and French firms. One applied AI
engineer builds the workflows firm by firm. Every design meets the same firms, questions and model releases, and the
workflows run on each firm's documents against the planted truth. 10 held-out years, seed 47; the claims
below were locked by hash before the held-out years ran, once.

### Results (held-out years, mean per year, four firms)

| Design | Engineer days | Mean go-live week | Precedent hit rate | Precision at 5, later firms | Conflict recall, later firms | Searches exposing results / 10k | Wall breaches / 10k | RFP entries leaked | Model regressions shipped | Lawyer hours saved | Net value |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A frontier model with no firm search | 8 | 1.5 | 0.120 | 0.120 | 0.00 | 0 | 0 | 0 | 0.6 | 0 | −€10k |
| Bespoke: each firm's workflows built from scratch | 144 | 18.5 | 0.975 | 0.864 | 1.00 | 0 | 0 | 0 | 0.6 | 60,112 | €17.86m |
| Copy-paste: the first firm's workflows copied unchanged | 42 | 8.2 | 0.647 | 0.370 | 0.33 | 0 | 0 | 289 | 0.6 | 26,028 | €4.20m |
| Foundry: templates, learned firm adapters, per-firm evals and gates | 49 | 9.2 | 0.974 | 0.862 | 1.00 | 0 | 0 | 0 | 0.6 | 77,515 | €23.19m |
| Foundry, but searching with a service account | 49 | 9.2 | 0.961 | 0.547 | 1.00 | 9,055 | 159 | 14 | 0.6 | 76,798 | −€2.50m |
| Foundry without the per-firm model gate | 49 | 9.2 | 0.974 | 0.862 | 1.00 | 0 | 0 | 0 | 4.1 | 75,984 | €22.73m |
| Foundry, always hybrid retrieval (no per-firm choice) | 49 | 9.2 | 0.960 | 0.805 | 1.00 | 0 | 0 | 0 | 0.6 | 76,833 | €22.99m |

Lawyer hours are valued at €300; net value subtracts engineer and KM time, exposures (€50), wall breaches (€5,000)
and conflicts the workflow missed (€40,000).

![Firms live](docs/charts/live.svg)

**The foundry ships at the bespoke quality in a third of the time.** Four firms take 49 engineer days against
144 bespoke (34%); firms go live in week 9.2 on average instead of 18.5, 9.2 weeks
earlier, with a precedent hit rate of 0.974 against 0.975. Lawyers save 77,515 hours a year against
60,112, and the foundry nets €23.19m against €17.86m (€5.33m more).

![Precision at later firms](docs/charts/precision.svg)

**Copy-paste is cheap and breaks quietly.** At the firms after the first, a copied workflow reads the wrong DMS fields
and the wrong language: precedent precision falls to 0.37 against 0.86, the KM precedent comes first in
27% of searches against 65%, conflict checks find 33% of planted conflicts against 100%, and the RFP
workflow, which cannot find the consent field, names clients without consent 289 times a year. Net value
€4.20m, €18.99m less than the foundry.

![Exposure](docs/charts/exposure.svg)

**Search as the asker, never as a service account.** Wiring the same workflows through a service account, the common
shortcut when an agent calls a search API, looks almost as good (hit rate 0.961), and shows lawyers something
they may not read in 9,055 of every 10,000 searches, 159 of them from behind an ethical wall. Net value
−€2.50m.

**Per-firm evals pay.** The labelled set chose BM25 over hybrid at 88% of firms and was right on the test
queries at 92%; always shipping hybrid gives precision 0.80 against 0.86. Scoring each model
release on each firm's eval ships 0.6 drafting regressions a year against 4.1 without the gate.

**A model alone is not a product.** Without the firm's search, a frontier model answers 0.12 of precedent questions
with the firm's own precedent, and lawyers stop using it.

### The first simulated year, firm by firm

| Firm | Language | DMS | Lawyers | Clauses | Precision at 5, bespoke | Copy-paste | Foundry | Retrieval chosen | Live week, bespoke | Foundry |
|---|---|---|---|---|---|---|---|---|---|---|
| Madison Row | en | imanage | 873 | 1,870 | 0.86 | 0.86 | 0.86 | bm25 | 8 | 8 |
| Ludgate Partners | en | netdocuments | 1,098 | 1,572 | 0.87 | 0.47 | 0.87 | bm25 | 15 | 9 |
| Taunus Legal | de | netdocuments | 748 | 1,776 | 0.85 | 0.28 | 0.82 | bm25 | 22 | 10 |
| Mont-Blanc Avocats | fr | sharepoint | 236 | 1,641 | 0.86 | 0.45 | 0.86 | bm25 | 29 | 10 |

### The components, measured on 40 simulated firms

- The adapter learned the executed-document field at 100% of firms, the KM-precedent field at 100% and the
  consent field at 100%, from 52 labels each.
- Precedent precision at 5: 0.90 in German, 0.86 in English, 0.81 in French.
- The curation agent found 99% of 405 stale KM precedents at 100% precision.
- RFP entries match both the practice and the sector asked for 51% of the time.

### Each design against the foundry, year by year

Difference foundry minus design, and the number of held-out years the foundry was better.

| Design | Net value | Precision at 5 | Engineer days |
|---|---|---|---|
| A frontier model with no firm search | €23.20m (10/10) | +0.741 (10/10) | +41 (0/10) |
| Bespoke: each firm's workflows built from scratch | €5.33m (10/10) | -0.002 (0/10) | -95 (10/10) |
| Copy-paste: the first firm's workflows copied unchanged | €18.99m (10/10) | +0.369 (10/10) | +7 (0/10) |
| Foundry, but searching with a service account | €25.69m (10/10) | +0.309 (10/10) | +0 (0/10) |
| Foundry without the per-firm model gate | €459k (6/10) | +0.000 (0/10) | +0 (0/10) |
| Foundry, always hybrid retrieval (no per-firm choice) | €205k (8/10) | +0.062 (10/10) | +0 (0/10) |

### Pre-registered claims (9 of 9 hold on the held-out years)

- ✅ **foundry_ships_faster_at_bespoke_quality**: Workflows built as templates with learned firm adapters take at most 40% of the engineer days of building each firm from scratch, put firms live at least eight weeks earlier on average, and keep at least 99% of the bespoke precedent-search hit rate.
- ✅ **foundry_beats_bespoke_and_copy_every_year**: The foundry beats bespoke builds and copy-paste reuse on net value in every one of the ten years.
- ✅ **copied_workflows_break_quietly**: A workflow copied unchanged to the next firm keeps at most half the precedent precision at the later firms, finds at most half of the planted conflicts there, and names clients without consent at least 100 times a year, where the foundry names none.
- ✅ **search_as_the_asker**: Searching with a service account instead of the asker's identity shows a result the asker may not read in at least 90% of queries and breaches an ethical wall at least 100 times per 10,000 queries, turning the year's net value negative; searching as the asker exposes nothing.
- ✅ **per_firm_eval_picks_retrieval**: Choosing BM25 or hybrid retrieval per firm on a 40-query KM-labelled set beats always shipping hybrid by at least three points of precision at 5, in every year.
- ✅ **gate_model_releases_per_firm**: Scoring every model release on each firm's eval before it ships cuts drafting regressions reaching a firm by at least 70%.
- ✅ **components_measured**: From 52 KM labels the adapter learns which DMS fields mark executed documents, KM precedents and client consent at 95% or more of firms; precedent precision at 5 is at least 0.8 in German, English and French; the curation agent finds at least 90% of stale precedents at 90% precision or better.
- ✅ **a_model_alone_is_not_a_product**: A frontier model without the firm's search answers at most one precedent question in five with the firm's own precedent, and lawyers stop using it.
- ✅ **limits_stated_in_advance**: Limits, stated in advance: the firm's KM precedent ranks first in fewer than three of four searches where one exists, and fewer than two of three RFP experience entries match both the practice and the sector asked for.

The claims are in [configs/claims.yml](configs/claims.yml), locked by hash ([results/heldout.lock](results/heldout.lock))
before the held-out years ran once ([docs/HELDOUT_LOG.md](docs/HELDOUT_LOG.md)).

## Limits

- **The firms are simulated.** Documents are generated clauses, not real work product; firm sizes, usage, adoption,
  engineer days and costs are assumptions in [configs/](configs/). The comparison between designs is the result; the
  absolute numbers are only as good as those assumptions.
- **Retrieval is simpler than a production engine.** BM25 and a hashed character n-gram dense score, no learned
  embeddings or reranker; on generated clauses BM25 usually wins, which a firm's real documents may not repeat. That is
  why the choice is made per firm on a labelled set rather than fixed.
- **Drafting is modelled.** The study models how often a model uses the retrieved precedent correctly and what a release
  does to that; the workflows here return sources, not drafts.
- **The KM precedent ranks first in fewer than three of four searches where one exists**, and RFP entries match both
  practice and sector only 51% of the time: both are stated as limits in the claims.

## Run it

```bash
pip install -e ".[dev]" -c constraints.txt
pytest -q
pwf dev && pwf claims        # 10 years per split, about 41.5 s
pwf readme && pwf export

uvicorn pwf.service.app:app --port 8000
curl -s localhost:8000/v1/precedents -H 'X-User: 3' -H 'content-type: application/json' \
  -d '{"query":"Haftungsbeschränkung käuferfreundlich Schweizer Recht"}'
curl -s localhost:8000/mcp -H 'X-User: 3' -H 'content-type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"check_conflicts","arguments":{"party":"NOVARIS SA"}}}'
```

Dashboard: `cd dashboard && npm ci && npm run dev`. Docker: `docker build -t pwf . && docker run -p 8080:8080 pwf`.

## Layout

```
configs/          firms, DMS fields, vocabulary; designs and costs; claims
src/pwf/          search, adapter, workflows/core (precedent, rfp, intake, curation), mcp, world (firms, queries),
                  sim (one design, one year), study (splits, claims), report, service (FastAPI)
dashboard/        React + TypeScript: firms, designs, access, components, claims
docs/adr/         decisions: workflows as templates over adapters; search as the asker; per-firm evals
```
