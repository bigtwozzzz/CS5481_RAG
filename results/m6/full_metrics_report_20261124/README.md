# M6 complete-metrics HTML report

Open `M6_完整指标报告.html`. The default view shows the original 25-question C/Hybrid holdout; a selector opens the latest 15-question C/Hybrid development run, `20261124T084732Z`. The HTML works offline and supports per-question expansion, filtering and browser printing to PDF. The existing HTML filename and Chinese presentation are retained.

Six metric groups are shown: retrieval, answers, citations, refusals, reliability and efficiency. Source fingerprints and machine-readable data are in `full_metrics.json`. Run `./.venv_m5/bin/python -B results/m6/full_metrics_report_20261124/build_report.py` to rebuild from the same local records without calling a model.

Unavailable measurements remain marked unrecorded, incomplete or unknown: complete per-question end-to-end timing, separate packing time, independent human semantic-support rates for all claims, and verified monetary pricing. Summed stage timings are approximations, not measured end-to-end latency. With no repair, post-repair pass rate is N/A rather than 100%.

Retrieval matching follows the M4 contract: normalize line breaks and repeated whitespace, then require the complete reference quotation in the specified article, preserving case and punctuation. This is not semantic paraphrase matching. Development results match the original literal metrics. Original holdout question 003 contains a paragraph break in gold that C chunks merge into a space: strict matching gives 19/20, while whitespace normalization gives 20/20. Both are recorded in `full_metrics.json` and explained in HTML. Gold, original summaries and frozen records were not modified.

Answer scores come from existing worksheets and are described as AI-assisted initial scoring with individual user adjudications, not complete independent human review. Only the retained C/Hybrid/k=5 runs are included. Dataset construction, gold and scoring ownership are documented in [M6](../../../documents/m6/M6.md). Development retrieval comparisons and B-configuration follow-ups are excluded from this delivery.
