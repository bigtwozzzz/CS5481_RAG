# M6 presentation notes

M6 covers question-set construction, gold annotations, dataset review, scoring templates, final-answer scoring and reporting. Dataset review is still pending independent human approval; filled answer scores are AI-assisted initial assessments with individual user adjudications.

## Slide 1: Dataset and scoring

40 English questions: development 15 across 6 events, holdout 25 across 10 different events. Model inputs contain only id and question. Reference answers, required facts and quotations remain on the evaluation side. Use the scoring guide to mark final answers and preserve reviewer provenance.

## Slide 2: M6 — three protocols on identical evidence

Development uses C/Hybrid/k=5 and CS5351/DeepSeek-V4-Flash. All protocols use the same per-call application limit of 8192 tokens and safety margin of 512. This is not a shared total compute budget. Gold is not sent to the model. Without verified pricing, monetary cost remains unknown.

## Slide 3: Protocols

G0 requests citations in answer text, with no citation hard check, review or repair. G1 produces structured output and applies citation hard checks, with no review or repair. G2 adds review and at most one repair; repair is conditional.

G0 citation coverage is not scored under the rubric. Stored 0/0 is an empty denominator, not 0%.

## Slide 4: Original development results

All three protocols have CORRECT 11/15, CORRECT_REFUSAL 3/15, PARTIAL 1/15 and required facts 25/28. G0 and G1 each use 15 calls. G2 uses 32 calls and about 2.57 times G1's total tokens; G0 uses fewer tokens than G1.

G2 removes one irrelevant sentence from m5_dev_009 without changing its label. Automatic review passes m5_dev_002 despite its incomplete location; its scored label remains PARTIAL. No correctness gain is observed.

## Slide 5: Original holdout results

Fresh retrieval is performed for 25 holdout questions, without reusing development evidence. All protocols have CORRECT 20/25, CORRECT_REFUSAL 5/25 and required facts 47/47. G0 and G1 each use 25 calls; G2 uses 50, including 25 reviews, with no repair.

At the time of the original note this was the sole saved holdout round, and it was not used for tuning. Later development reruns are not a fresh independent holdout. Any changes to the frozen model, budget, prompts or evidence settings after observing results require a new freeze identifier.
