# M5 documentation

Current operation: [M5 run guide](../../M5_README_FIRST.md). Dataset construction and evaluation: [M6 evaluation](../m6/M6.md). Protocol experiments and scores: [M6](../m6/M6.md). Current report and measurement limits: [report README](../../results/m6/full_metrics_report_20261124/README.md).

Use `scripts.m5_generation.b_cli` for G2 single/batch runs, and `scripts.m6_evaluation.protocol_driver` for G0/G1/G2. Pass only question inputs to generation; join gold by id on the evaluation side. Explicit `--generate` enables API calls. `--dry-run` only checks readiness.

The CityU gateway model is `CS5351/DeepSeek-V4-Flash`; select `configs/m5_budget_cityu_cs5351.json` explicitly. The built-in `deepseek-flash` profile remains available. Tokenizer budgets cover generation, review and repair. The gateway returns usage; without verified pricing monetary cost remains unknown.

- [Token budgeting](TOKEN_BUDGET.md)
- [Public contracts](PUBLIC_CONTRACTS.md)
- [A/B/C engineering handoff](M5_ABC_HANDOFF_FOR_D_中文.md)
- [Recorded engineering evidence](handoff_evidence/INDEX.json)

Versioned teaching and handoff documents retain the state at their delivery date. Their historical pending-work statements do not describe current project completion. Saved original runs, hashes and regression fixtures remain unchanged. Independent human quality acceptance is still distinct from automatic review.
