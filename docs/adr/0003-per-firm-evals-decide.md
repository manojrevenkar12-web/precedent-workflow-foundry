# 0003: Per-firm evals choose retrieval and gate model releases

## Context

Hybrid retrieval is the usual default; on some document collections plain BM25 is better. A model release can improve
English drafting and degrade German.

## Decision

Each firm gets a 40-query labelled set. It picks BM25 or hybrid for that firm, and every model release is scored on it
before the firm gets the release.

## Consequences

About two hours of a KM lawyer's time per firm. In the study the per-firm choice beats always-hybrid in every year and
the gate cuts drafting regressions reaching a firm by about 90%.
