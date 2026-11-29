# M6 C/Hybrid evaluation plan and records

M6 owns dataset creation, gold annotations, dataset review, scoring templates, final-answer scoring and reporting. See [M6](M6.md) for the complete record and [the scoring guide](ANSWER_SCORING_v1.md) for labels. The retained retrieval configuration is M4 C/Hybrid/k=5, candidate_k=30, RRF 60, 1024 embedding-tokenizer tokens and skip_continue_dedup_v1. No development retrieval-comparison grid or B follow-up is included in this delivery.

## Inputs and controls

Question-only inputs live under `data/evaluation/inputs/`; references, facts and source spans remain under `data/evaluation/`. Files keep their historical names and hashes. G0/G1/G2 must use identical questions, evidence, model and per-call budget within a split. Development evidence is `m5_runs/d_dev_retrieval/C_hybrid_k5_skip`; holdout evidence is `m5_runs/m6_holdout_20261122T180540/C_hybrid_k5_skip`. The legacy development directory name is retained for manifest compatibility.

The model is CS5351/DeepSeek-V4-Flash with `configs/m5_budget_cityu_cs5351.json`: 8192 tokens per call, including a 512-token safety margin. Shared per-call limits do not imply equal total compute. Verified prices and provider tokenizer parity remain unavailable. Cost stays unknown.

G0 uses g0_prompt_citation_v1.txt and asks for citations without hard validation, review or repair. G1 uses structured generation plus hard citation checks, without review or repair. G2 adds automatic review and at most one shared repair. b_cli is G2 only; the evaluation driver runs all three. A dry-run, disabling repair alone or deleting a G2 review does not establish G0/G1.

## Replay with a new run identifier

With gateway credentials already in the environment, the following creates new paid protocol runs. It is a reproduction recipe, not a claim that another run was performed during consolidation. Choose a new output directory for every protocol; retain all old output records.

```bash
.venv_m5/bin/python -B -X utf8 -m scripts.m6_evaluation.protocol_driver \
  --protocol G2 \
  --retrieval-run m5_runs/d_dev_retrieval/C_hybrid_k5_skip \
  --budget-profile configs/m5_budget_cityu_cs5351.json \
  --max-items 15 --network-retries 0 \
  --output-dir m5_runs/NEW_C_RUN/G2 --generate
```

For G0 or G1, change both the protocol and output suffix. Omitting --generate prints the plan without model calls. A new run is not an independent test on previously observed data.

## Scoring and verification

Create score sheets from `data/evaluation/answer_score_sheet.csv`, applying ANSWER_SCORING_v1.md. Match ids, then check pipeline path, hash, request id and evidence before reading final answers. Record every required fact, answer label, citation coverage, irrelevant additions, repair use and adjudication. Separate independent human approval from AI-assisted initial assessment; the existing scores have the latter provenance with individual user decisions. Exclude calibration and blank placeholders from denominators.

Use check_answer_scores.py and summarize_run.py for record validation and aggregation. Their passing checks verify consistency, not semantic correctness. Keep physical request counts and missing-usage outcomes; unknown monetary values remain null. API-call percentiles are not user-visible end-to-end latency.

## Frozen and later records

Original freeze: `results/m6/freeze_20261122_dev_protocols.json`. Original development: `m6_dev_protocols_20261122T165403`. Original holdout: `m6_holdout_20261122T180540`. Later C development records: `m6_dev_C_hybrid_k5_skip_repeat_20261124T082931Z` and `m6_dev_C_hybrid_k5_skip_20261124T084732Z`. Scores and aggregates live under matching `results/m6/<run_id>/scores/` paths when available; full pipelines remain local under m5_runs.

The freeze snapshot follows the development run; its flags record their creation-time state. The historical draft in configs/m6 is a planning/checker fixture, not a current completion statement. Frozen manifest checking also requires a clean working tree; this documentation cleanup does not claim that check passed. Changes after observing holdout require a new freeze identifier and explicit disclosure.
