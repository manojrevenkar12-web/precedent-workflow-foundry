# 0001: Workflows are templates; everything firm-specific lives in an adapter

## Context

Each firm stores the same facts under different names: an executed document is `status=FINAL` in one iManage library,
`doc_state=Executed` in NetDocuments, `Version=signed` in SharePoint. Clause headings, languages and legal forms differ
too. A workflow that hard-codes one firm's names works there and silently fails at the next.

## Decision

Workflows take an `Adapter` and never name a field. Adapters are learned from a few dozen KM-labelled examples on top of
a multilingual template. Unknown fields fall back to the safe behaviour (no status filter is better than a wrong one; a
client whose consent cannot be read is not named).

## Consequences

A new firm costs about three engineer days instead of thirty-six. In the study, copying the first firm's workflows
unchanged halves precision at the next firms and names clients without consent hundreds of times a year.
