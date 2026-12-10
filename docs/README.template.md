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
- **The adapter is learned, not hand-written.** From {{labels}} examples a KM lawyer labels, the adapter learns which DMS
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

Each simulated year, {{firms}} firms sign: different languages, DMS, field names, sizes (200 to 1,500 lawyers), clause
headings and governing laws; about 2,000 clauses and 50 to 80 matters each, with teams, open practice groups and
ethical walls. Lawyers ask in their own words, a quarter of them in English at German and French firms. One applied AI
engineer builds the workflows firm by firm. Every design meets the same firms, questions and model releases, and the
workflows run on each firm's documents against the planted truth. {{years}} {{split}} years, seed {{seed}}; the claims
below were locked by hash before the held-out years ran, once.

### Results ({{split}} years, mean per year, four firms)

| Design | Engineer days | Mean go-live week | Precedent hit rate | Precision at 5, later firms | Conflict recall, later firms | Searches exposing results / 10k | Wall breaches / 10k | RFP entries leaked | Model regressions shipped | Lawyer hours saved | Net value |
|---|---|---|---|---|---|---|---|---|---|---|---|
{{table}}

Lawyer hours are valued at €300; net value subtracts engineer and KM time, exposures (€50), wall breaches (€5,000)
and conflicts the workflow missed (€40,000).

![Firms live](docs/charts/live.svg)

**The foundry ships at the bespoke quality in a third of the time.** Four firms take {{days_f}} engineer days against
{{days_b}} bespoke ({{days_ratio}}); firms go live in week {{wk_f}} on average instead of {{wk_b}}, {{wk_gain}} weeks
earlier, with a precedent hit rate of {{hit_f}} against {{hit_b}}. Lawyers save {{hours_f}} hours a year against
{{hours_b}}, and the foundry nets {{net_f}} against {{net_b}} ({{gain_b}} more).

![Precision at later firms](docs/charts/precision.svg)

**Copy-paste is cheap and breaks quietly.** At the firms after the first, a copied workflow reads the wrong DMS fields
and the wrong language: precedent precision falls to {{p5l_c}} against {{p5l_f}}, the KM precedent comes first in
{{g1_c}} of searches against {{g1_f}}, conflict checks find {{cr_c}} of planted conflicts against {{cr_f}}, and the RFP
workflow, which cannot find the consent field, names clients without consent {{rfpl_c}} times a year. Net value
{{net_c}}, {{gain_c}} less than the foundry.

![Exposure](docs/charts/exposure.svg)

**Search as the asker, never as a service account.** Wiring the same workflows through a service account, the common
shortcut when an agent calls a search API, looks almost as good (hit rate {{hit_sa}}), and shows lawyers something
they may not read in {{exp_sa}} of every 10,000 searches, {{br_sa}} of them from behind an ethical wall. Net value
{{net_sa}}.

**Per-firm evals pay.** The labelled set chose BM25 over hybrid at {{bm25_share}} of firms and was right on the test
queries at {{choice_right}}; always shipping hybrid gives precision {{p5_h}} against {{p5_f}}. Scoring each model
release on each firm's eval ships {{reg_f}} drafting regressions a year against {{reg_ng}} without the gate.

**A model alone is not a product.** Without the firm's search, a frontier model answers {{alone}} of precedent questions
with the firm's own precedent, and lawyers stop using it.

### The first simulated year, firm by firm

| Firm | Language | DMS | Lawyers | Clauses | Precision at 5, bespoke | Copy-paste | Foundry | Retrieval chosen | Live week, bespoke | Foundry |
|---|---|---|---|---|---|---|---|---|---|---|
{{firm_rows}}

### The components, measured on {{nfirms}} simulated firms

- The adapter learned the executed-document field at {{fl_final}} of firms, the KM-precedent field at {{fl_gold}} and the
  consent field at {{fl_consent}}, from {{labels}} labels each.
- Precedent precision at 5: {{p5_de}} in German, {{p5_en}} in English, {{p5_fr}} in French.
- The curation agent found {{cur_r}} of {{stale}} stale KM precedents at {{cur_p}} precision.
- RFP entries match both the practice and the sector asked for {{rfp_f}} of the time.

### Each design against the foundry, year by year

Difference foundry minus design, and the number of {{split}} years the foundry was better.

| Design | Net value | Precision at 5 | Engineer days |
|---|---|---|---|
{{cmp_table}}

### Pre-registered claims ({{held}} hold on the {{split}} years)

{{claims}}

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
  practice and sector only {{rfp_f}} of the time: both are stated as limits in the claims.

## Run it

```bash
pip install -e ".[dev]" -c constraints.txt
pytest -q
pwf dev && pwf claims        # {{years}} years per split, about {{seconds}} s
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
