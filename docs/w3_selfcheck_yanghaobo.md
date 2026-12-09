# w3 自查表（A：图谱与数据工程）　2026-12-08

> 工作目录：`work/work3/pi`；w3 内容已于 2026-12-09 合并提交至 work1_pi 并推送 main（dff3135…37c7927 + 交付件提交 77f38ed）；work2/pi 快照未动。
> 实验环境：本机 Neo4j 容器 `neo4j-zmt`（bolt://localhost:7687，Browser http://localhost:7474），已重建为 w3 口径 48/43；
> 队友各自在本机起容器复跑，仓库 seed 是唯一真源。

## 1. 已完成（对照第三周要求 A 侧四项）

| 要求 | 产物 | 实测 |
| --- | --- | --- |
| ① 失败样本 Cypher 查询执行结果（路径匹配/不匹配） | `eval/before/cypher_evidence.md|json`、`eval/after/cypher_evidence.md|json` | 逐边 MATCH 56/56；订单层 1/20→20/20；历史断点（C_CLOTHING / S_R1_package / P003 映射）只读重放，0 行不匹配输出+断点定位 |
| ② 无图谱分支运行输出 | `eval/before/vector_baseline_top5.jsonl|summary.json`、`eval/after/` 同名 | 同批 20 条：hit@1 9/16、hit@5 12/16、MRR 0.6187（修复前后一致，订单修复不影响文本检索） |
| ③ 图谱错误统计表 | `docs/w3/graph_error_stats.md|csv`（表头含 task_id，20 条全列） | 三态归因：路径匹配 20 / 图谱路径错误 0 / 多跳断裂 0；订单层缺口单列（19 缺失+t_006 冲突→0） |
| ④ 边界 case、修复后复测输出 | `eval/before|after/boundary_cases.md|json`、`docs/w3/fix_comparison.md` | 边界 12/12 PASS（第 7/15 天含边界、第 8/16 天窗口外、E02）；修复后同批复测 order_ready 1/20→20/20、天数冲突 1→0、路径核验 20/20 无回归 |

支撑对照实验（w3 任务①）：基线（无图谱）与图谱分支同批 20 条均已跑通，只换检索层；
图谱分支 20/20 路径全对且有 rule_evidence，基线 hit@5 仅 12/16 且无路径输出——对比数字见 fix_comparison.md。

## 2. 修复内容（以标注为准，组长已确认方向）

- `graph/seed/orders.csv`：10 笔自编号 → 20 笔标注订单号（`eval/w3/build_orders_snapshot.py` 生成，可复跑）；
  t_006 signed_date=2026-11-21（参考日 2026-11-28 → 正好第 7 天）；原表备份 `orders_w2_backup.csv`。
- 期望值联动：verify_week2.py（Order 20）、a2_acceptance_demo.py（48/43、订单 20）、init_graph.py 报告模板。
- 图谱结构（28 结构节点/23 结构关系）、5 条 Cypher、retrieval.py 接口四字段：**未动**。
- 全套回归（本机 neo4j-zmt）：check_seed 10/10、init --reset 48/43 孤立 0 外键 0、verify 16/16、
  retrieval 自测 10/10、path_check 20/20、基线 7 chunk、a2_acceptance_demo 10/10。

## 3. 未做 / 卡在谁

| 事项 | 卡谁 |
| --- | --- |
| 通知队友拉新 seed 重建 | 已推送 main；群里通知 C/E git pull + init_graph --reset（W3-02） |
| 超窗裁决口径统一（t_004/t_015） | D 出契约 v1.2 + 会签（W3-03）；A 侧字段已就位 |
| E02 样本 product_id 映射复核 | D（W3-04） |
| C_DIGITAL/C_FRESH 补规则 | 组长决定（W3-07），本轮未补 |
| ~~w3 截图~~ 已完成：4 张存 docs/screenshots/（W3-08 闭环） | — |
| 评测图片 20 张 | B（W3-09），与 A 无关仅记录 |

## 4. 风险

- 队友本地库与本目录口径暂不一致（38/33 vs 48/43）：提交远程并通知拉取前，C/E 按标注订单号跑各自本机库仍会 E03；
  已在待确认清单置顶提醒，重建命令一条即可。
- C/E 超窗口径相反未会签：正式评测 t_004/t_015 存在必错风险，与 A 代码无关，但影响全组指标。
- 已提交推送 main（2026-12-09）；队友拉取前各自本地库仍是 38/33，需群通知同步。

## 5. 复跑方式（一键全套）

```bash
cd ~/test/zmt/work/work3/pi
python3 graph/seed/check_seed.py
python3 graph/init_graph.py --reset --log-dir eval/w3/logs
python3 graph/verify_week2.py --json docs/verify_week2.json
python3 graph/retrieval.py --self-test
python3 eval/path_check.py --out-dir eval/after
python3 graph/baseline/build_index.py && python3 graph/baseline/run_tasks.py --out eval/after/vector_baseline_top5.jsonl --summary eval/after/vector_baseline_summary.json
python3 eval/a2_acceptance_demo.py
python3 eval/w3/order_precheck.py --out eval/after/order_precheck.json
python3 eval/w3/cypher_evidence.py --out-dir eval/after
python3 eval/w3/boundary_cases.py --out eval/after/boundary_cases.md
python3 eval/w3/error_stats.py
```

> 注意：本目录 `.env` 指向本机 bolt://localhost:7687（neo4j-zmt）。队友拉取本目录后
> 各自跑 `python3 graph/init_graph.py --reset` 即得同口径 48/43。