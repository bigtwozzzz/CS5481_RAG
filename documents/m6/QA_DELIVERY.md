# Development and holdout dataset delivery

The current dataset version is 1.1.0. User-supplied review prompted two corrections: a training location and the span supporting actors' full names. See `QA_REVIEW_v1.1.md`; version 1.0.0 remains under `data/evaluation/revisions/v1.0.0/`. The review is recorded as user-supplied feedback, without claiming verified reviewer identity or formal human approval.

The dataset contains 40 English questions: 15 development questions across 6 events and 25 holdout questions across 10 other events. Development contains 12 answerable and 3 unanswerable questions; holdout contains 20 answerable and 5 unanswerable questions. Topics include scientific research, education policy, property searches, product launches, transport plans, cultural heritage and rescue incidents.

Files and guidelines are under `data/evaluation/`; existing historical QA and experiment records were not overwritten. Gold is stored in `m5_dev.json` and `m5_holdout.json`. Model inputs are separate files under `inputs/`, containing only id and question. Reference answers, source quotations, character spans, required facts, missing information and corpus-scan records stay in gold.

Development labels remain subject to independent human review. At delivery, holdout files were read-only and sealed by SHA-256, before retrieval or generation. The original holdout experiment and later follow-ups have since been recorded; consult [M6](M6.md) and the [current report](../../results/m6/full_metrics_report_20261124/README.md) for chronology and independence limits. A sealed candidate release does not imply independent human acceptance.

The agent read the anchor articles, checked all 8 unanswerable questions and ran lexical event scans over the corpus, recording relevant field contexts. The human review worksheet `human_review.csv` still awaits actual reviewers; all question-level human statuses are PENDING. Agent checks do not replace human review, so this dataset must not be described as independently human-validated gold.

These are the original delivery review requirements. A previously used holdout is no longer unseen. Subsequent changes must be versioned without overwriting frozen releases.

Run `python -m scripts.m6_evaluation.validate_qa` to check data integrity. Results are saved in `qa_validation.json` beside this document. The script performs no retrieval or API calls and does not score model answers. See `data/evaluation/annotation_guidelines.md` for annotation rules, review steps, field definitions and sealing boundaries.
