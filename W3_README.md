# work3/pi — 第 3 周 A 侧产物（图谱与数据工程）

> 2026-12-08　|　角色 A　|　口径：以标注为准（组长已确认方向）　|　**已提交远程 main（2026-12-09）**
> w3 改动最初在本目录完成，已于 2026-12-09 合并提交至 `work1_pi` 并推送 main（dff3135…3aeabde）；本目录与仓库内容一致。`work2/pi` 为 w2 冻结快照，保持未动。
> 全部实验在本机 Neo4j 容器 `neo4j-zmt`（bolt://localhost:7687 / Browser http://localhost:7474）完成，
> 已重建为 w3 口径 48/43；队友各自在本机起容器复跑，仓库 seed 是唯一真源。

## 第三周要求 A 侧四项 → 产物对照

| 要求 | 产物路径 |
| --- | --- |
| 失败样本 Cypher 查询执行结果（路径匹配/不匹配） | `eval/before/cypher_evidence.md`、`eval/after/cypher_evidence.md`（含逐边 MATCH、订单层失败样本、历史断点重放与对照组） |
| 无图谱分支运行输出 | `eval/before/vector_baseline_top5.jsonl` + `vector_baseline_summary.json`（after 同名；20 条同批，hit@1 9/16、hit@5 12/16、MRR 0.6187） |
| 图谱错误统计表 | `docs/w3/graph_error_stats.md` / `.csv`（表头含 task_id，20 条全列，三态归因+订单层+标注缺口） |
| 边界 case、修复后复测输出 | `eval/before/boundary_cases.md`、`eval/after/boundary_cases.md`（12/12 PASS）；`docs/w3/fix_comparison.md`（修复前后同批对比） |

## 关键数字（修复前 → 修复后）

| 指标 | before | after |
| --- | --- | --- |
| 节点 / 关系 | 38 / 33 | **48 / 43** |
| 订单就绪 order_ready | 1/20 | **20/20** |
| t_006 天数冲突 | 图 1 天 vs 题面 7 天 | **一致（7 天）** |
| 路径核验 | 20/20 | 20/20（无回归） |
| 完整性校验 | 16/16 | 16/16 |
| 检索自测 / 验收演示 | 10/10 / — | 10/10 / 10/10 |
| 边界 case | 12/12 | 12/12 |
| 无图谱分支 hit@5 | 12/16 | 12/16（数据修复不影响文本检索） |

## 目录导航

- `docs/w3/` — 错误统计表、修复前后对比报告（交 D 汇总的核心表格）
- `docs/w3_confirm_list.md` — w3 待确认清单（9 项，含超窗会签、提交与队友同步、E02 映射复核）
- `docs/w3_selfcheck_yanghaobo.md` — w3 自查表（已完成/未做/卡谁/风险 + 一键复跑）
- `eval/before/`、`eval/after/` — 修复前后全套实测证据（md/csv/json/log，全部脚本生成）
- `eval/w3/` — w3 新增脚本：order_precheck / cypher_evidence / boundary_cases / build_orders_snapshot / error_stats
- `graph/seed/orders.csv` — 对齐标注的 20 笔订单快照；`orders_w2_backup.csv` 为 w2 原表备份
- `docs/graph_report.md`、`docs/verify_week2.json` — 本次真实执行生成（48/43 口径）

## 截图（W3-08 已完成，2026-12-08，均带页面标题/命令行，真实运行截取）

| 文件名 | 内容 |
| --- | --- |
| `docs/screenshots/w3_graph_counts_48_43.png` | Neo4j Browser：6 类节点计数（Order 20）+ 总数 48/43 |
| `docs/screenshots/w3_cypher_fail_match.png` | 订单 Cypher 对照：旧号 O20261125001 → no records（不匹配）；标注号 O20261129001 → 1 行（匹配，signed_date 2026-11-25 / P001） |
| `docs/screenshots/w3_no_graph_branch.png` | 终端实跑 run_tasks.py：hit@1 9/16、hit@5 12/16、MRR 0.6187 |
| `docs/screenshots/w3_boundary_retest.png` | 终端实跑：边界 case 12/12 PASS + 复测 order_ready 20/20、冲突 0 |

## 遗留提醒（与 A 代码无关但影响全组）

- 超窗裁决：C v1.4（窗口外→需人工）与 E 1.1（读 outside_window_decision）口径相反，
  t_004/t_015 正式评测存在必错风险，急待 D 出契约 v1.2 会签（W3-03）。
- 已推送 main；队友 git pull 前各自本机容器仍是旧订单口径，按标注订单号跑会 E03——请群里通知同步（W3-02）。