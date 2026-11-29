# QA source review and revision record

The dataset was updated to 1.1.0 following user-supplied review. The agent rechecked two specific issues against the same 3,152-document corpus snapshot. No external knowledge, retrieval results or generated answers were used to adjust labels.

## Corrections

`m5_dev_002` asks where training was completed and in which year. The old answer gave only ESA and 2024, leaving the location incomplete. The revised reference answer states that ESA astronaut training was completed in 2024 at the European Astronaut Centre in Cologne, Germany. Required facts cover the centre, year, city and country. An exact source quotation containing the full location was added, and the year evidence was retained. The reference answer in the human review worksheet was updated accordingly.

For `m5_holdout_003`, the answer and actor-to-role mapping were correct, but the old quotation contained only the surnames Scott and Fraser. Its start was extended to the opening paragraph to include Andrew Scott and Brendan Fraser in full, while retaining the following paragraph's role mapping. Character spans were recalculated and checked against the source.

## Review scope and status

The user-supplied review reported that the 40 reference answers broadly matched their sources, all 8 unanswerable questions lacked the requested facts, and the 16 events and 20 related articles were not reused across splits. Reviewer identity and formal release approval were unspecified, so PENDING entries were not automatically changed to human APPROVE. Both corrections were rechecked against their sources.

Development remains 15 questions (12 answerable, 3 unanswerable, 6 events); holdout remains 25 questions (20 answerable, 5 unanswerable, 10 other events). Questions, answerability, event mappings and question-only JSONL files did not change. The other 38 gold records are byte-for-byte unchanged from the preceding revision.

## Versioning and sealing

Previous gold, manifest and human worksheets remain under `data/evaluation/revisions/v1.0.0/`. The new manifest records the previous manifest SHA-256, revision reasons, the two changed questions and new fingerprints. Holdout files were restored to read-only; question-only input hashes remained unchanged.

No development or holdout retrieval, generation, automated judging or parameter selection was performed as part of this revision. Later experiments are recorded separately in [M6](M6.md).

Structure, source spans, historical exclusions, event separation and input-leakage checks passed; results are in `qa_validation.json`.
