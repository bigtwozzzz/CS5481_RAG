# M5 当前运行入口

更新：2026-11-29。M4 本机检索、学校网关生成、开发集及原保留集 G0/G1/G2 已有运行记录。运行与质量评分分开：评分来源和未完成项以报告为准。

- 题集、金标准与评分：[M6 数据集与评估](documents/m6/M6.md)。
- 实验与评分：[M6](documents/m6/M6.md)。
- 最新综合展示：[完整指标报告说明](results/m6/full_metrics_report_20261124/README.md)。
- 批量接口：[A/B/C 交接](documents/m5/M5_ABC_HANDOFF_FOR_D_中文.md)，其交付时点限制须结合本文阅读。

M4 使用 `.venv/bin/python`（Python 3.11）；M5 使用 `.venv_m5/bin/python`（Python 3.13）。本地语料、数据库和模型缓存位于 `.local-m4/`。

## 离线验证与输入检查

从项目根目录执行：

```bash
.venv_m5/bin/python -B -X utf8 -m unittest discover -s tests -p 'test_m5*.py'
.venv/bin/python -B -X utf8 -m scripts.m4_retrieval.cli --input-jsonl examples/m5/a_smoke_questions.jsonl --packing-policy skip_continue_dedup_v1 --check-only
.venv_m5/bin/python -B -X utf8 -m scripts.m5_generation.b_cli --input-jsonl examples/m5/a_smoke_questions.jsonl --work-base .local-m4 --m4-python .venv/bin/python --budget-profile configs/m5_budget_cityu_cs5351.json --packing-policy skip_continue_dedup_v1 --top-k 5 --network-retries 0 --max-items 2 --dry-run
```

`--dry-run` 会在上述输入方式下真实检索并检查生成预算，API 调用为零。测试数量随代码变化，以本次输出为准；历史 261/263/268 项记录仅说明当时版本。

## 学校网关真实生成

网关已验证：`https://llm.cs.cityu.edu.hk/v1`，本地已成功使用的模型是 `CS5351/DeepSeek-V4-Flash`。在当前进程提供 `M5_API_BASE` 和 `M5_API_KEY`；入口不会自动加载 `.env`。已有本地 `.env` 的有效性应以实际请求为准。不要把密钥写进说明、结果或提交。

将下例路径替换成预检查输出中实际存在的检索目录：

```bash
.venv_m5/bin/python -B -X utf8 -m scripts.m5_generation.b_cli --retrieval-run m5_runs/YOUR_RUN/retrieval --budget-profile configs/m5_budget_cityu_cs5351.json --max-items 2 --network-retries 0 --generate
```

`--generate` 开启付费请求；两题、零网络重试最多八次物理请求。默认内置模型仍是 `deepseek-flash`，学校网关运行须显式选择新预算配置。原配置保留。8192 token 是应用的单次调用上限，512 是安全余量；服务端分词一致性尚未验证。网关返回用量；缺少已核对价目时金额保持未知。

## 批量关联和实验复用

输入 JSONL 推荐仅含 `id`、`question`。金标准保留在评估侧。按 `id` 关联 `predictions.jsonl`，按其 `pipeline_file`、`pipeline_sha256` 验证并读取逐题过程。保留检索、打包、生成、修复、审核及最终答案。

`b_cli` 是 G2。G0/G1/G2 对照用 `scripts.m6_evaluation.protocol_driver`；已保存的实验记录和冻结配置见 M6 报告。固定 C 证据可从 `m5_runs/d_dev_retrieval/C_hybrid_k5_skip` 复用，C 实验评分及汇总在 `results/m6/`。原保留集已运行，后续追加实验必须标明时序，不能再次称为未见保留集。

自动审核通过与 COMPLETE 表示流程结果，不能代替独立人工评分。完整独立人工语义审核、核对后的金额、完整逐题端到端计时仍未具备，详见综合报告。
