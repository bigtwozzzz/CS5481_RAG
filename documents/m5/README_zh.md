# M5 中文入口

当前操作步骤见 [M5 运行说明](../../M5_README_FIRST.md)。题集、金标准及评分见 [M6 evaluation](../m6/M6.md)，生成对照和评分见 [M6](../m6/M6.md)，最新报告及评分来源见 [完整指标说明](../../results/m6/full_metrics_report_20261124/README.md)。

项目已集成批量检索、模型分词预算、生成、引用检查、审核和一次修复。推荐 `scripts.m5_generation.b_cli`；G0/G1/G2 实验使用 `scripts.m6_evaluation.protocol_driver`。学校网关须显式指定 `configs/m5_budget_cityu_cs5351.json`，用量可记录，未经核对的费用保留未知。

输入 JSONL 仅放 `id`、`question`；金标准留在评估侧。按预测行中的路径和哈希读取全过程。每次运行使用新目录。离线预检查不产生答案，真实生成须显式 `--generate`。

早期安装包的 `INSTALL_M5.py`、原作者 Windows 绝对路径和旧版演示命令已不作为本机安装步骤。版本化模块文档和历史结果保留供追溯。
