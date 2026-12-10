# Held-out log

The held-out years ran once, on 2026-12-10, after the claims were locked.

- Claims: `configs/claims.yml`, sha `2cff3ba3a07037a4`, committed at `2c18f2e`.
- Held-out seed 47, 10 simulated years of 4 firms each, 41.5 s.
- Result: 9 of 9 claims hold.

| | Dev | Held-out |
|---|---|---|
| Foundry engineer days | 49 | 49 |
| Foundry mean go-live week | 9.2 | 9.2 |
| Bespoke mean go-live week | 18.5 | 18.5 |
| Foundry precedent hit rate | 0.979 | 0.974 |
| Bespoke precedent hit rate | 0.982 | 0.975 |
| Copy-paste precision at 5, later firms | 0.344 | 0.370 |
| Copy-paste RFP entries leaked | 359 | 289 |
| Service-account wall breaches / 10k | 216 | 159 |
| Foundry net value (€m) | 22.19 | 23.19 |
| Bespoke net value (€m) | 17.24 | 17.86 |
| Model regressions, foundry / no gate | 0.4 / 3.7 | 0.6 / 4.1 |

The closest call was the bespoke-quality check: the foundry's hit rate was 0.974 against 0.975
bespoke, inside the 1% allowed; the learned adapter misses a clause heading when no labelled example shows it. The
service account's net value stayed negative (-2.50 €m) but by less than on dev.

Nothing was changed after the run except regenerating README.md, the charts and the dashboard data.
