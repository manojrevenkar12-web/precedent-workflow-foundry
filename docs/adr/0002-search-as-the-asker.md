# 0002: Search as the asker, with access applied before ranking

## Context

When an agent calls a search API, the quick integration uses one service account. Results look as good, often
better, because more documents are in reach. Some of them are from matters the lawyer is not staffed on, or behind an
ethical wall.

## Decision

Every call carries the asker's identity, from the session (SSO header for REST, the authenticated MCP session for
tools). The mask is applied before ranking, so nothing outside it is ranked, counted or summarised. MCP tools refuse a
user argument.

## Consequences

In the study a service account shows a result the asker may not read in about nine of ten searches and breaches an
ethical wall in about two of a hundred, turning the year's net value negative.
