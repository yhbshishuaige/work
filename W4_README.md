# work4/pi — 第 4 周 A 侧产物（七簇场景扩充）

> 2026-12-22　|　角色 A（图谱与数据工程）　|　当前口径：**86 节点 / 77 关系**（结构 58 + 订单 28）
> 对照任务：《12.21-12.22 分工》A 侧——“扩充判定场景（商品规则）；最终图表布局要有正常完整链路 7 簇；图谱在现有库追加，结构和之前保持一致，保证查询语句正常跑。”
> 代码在 `work1_pi` 维护，`work4/pi` 为本周交付快照；队友拉取后执行 `python3 graph/init_graph.py --reset` 即同口径。

## 一、本周要求 → 产物对照

| 要求 | 产物路径 | 实测 |
| --- | --- | --- |
| 扩充判定场景（商品规则） | `graph/seed/{categories,products,rules,windows,standards,orders}.csv` | 追加 4 品类 / 8 商品 / 4 规则 / 4 窗口 / 10 标准 / 8 订单 → 86/77；既有 P001–P010、R1–R3、20 订单、4 条 E02 不变 |
| 图谱在现有库追加，结构保持一致 | `graph/init_graph.py`、`docs/w4/incremental_append.md`（增量不带 `--reset` 实测记录） | 从 w3 48/43 直接增量到 86/77，未删旧节点；`--reset` 连跑两次幂等；6 节点 5 关系、3 约束 2 索引未改 |
| 保证查询语句正常跑 | `eval/w4/cluster_check.py`、`eval/w4/cluster_check.md|json` | **24/24 PASS**：5 条 Cypher 全量回归、7 条规则 × 17 标准 17 组 4 跳、7 簇边界 14/14、4 条 E02 保持 |
| 最终图表布局有正常完整链路 7 簇 | `docs/screenshots/w4_graph_7clusters.png`、`docs/w4/graph_7clusters.json` | 4×2 面板：R1–R7 七簇完整链路（Product→Category→Rule→Window→Standard）+ E02 对照；数据来自真实 Neo4j |
| 新增场景给 B 补图 / D 标注 | `eval/w4/w4_scenario_tasks_proposal.json`、`docs/w4/scenario_catalog.md` | 8 条（2 条/新增簇），字段对齐 tasks.json，含补图说明；**不改 D 的 `eval/input/tasks.json`** |
| 原功能回归 | `eval/w4/path_check.*`、`docs/verify_week2.json` | check_seed 10/10；verify 16/16；检索自测 10/10；原 20 条路径 20/20；w3 边界 12/12；a2 demo 10/10 |
| 补登报告指出的变更记录 | `docs/changelog.md` | 补登 1.1.1 的品类/商品重编号、`outside_window_decision` 列新增；w4 记 1.3 |
| 文档 / 交付件 | `w4杨昊博图谱与数据工程1.3.xlsx`、`第四周报告_w4杨昊博.docx`、`docs/w4/w4_selfcheck_yanghaobo.md`、`docs/w4/w4_confirm_list.md` | 十页 xlsx + 报告 + 4 段自查 + 8 项待确认 |

## 二、七簇数据一览（w4 = w3 的 3 簇 + 新增 4 簇）

| 簇 | 品类 | 商品 | 窗口 | 规则结论 | 窗口外 | 标准数 | 标准 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | C_MOBILE 手机数码 | P001、P002 | 7 天 | 可退换 | 不可退换 | 4 | 裂痕、缺件、包装破损、污渍（既有） |
| R2 | C_APPLIANCE 家用电器 | P003、P004 | 15 天 | 需人工 | 不可退换 | 1 | 无明显破损（既有） |
| R3 | C_APPAREL 服饰鞋包 | P005、P006 | 7 天 | 不可退换 | 不可退换 | 2 | 污渍、缺件（既有） |
| R4 | C_BEAUTY 美妆个护（新） | P011、P012 | 7 天 | 可退换 | 不可退换 | 3 | 裂痕、缺件、包装破损 |
| R5 | C_HOME 家居日用（新） | P013、P014 | 15 天 | 不可退换 | 不可退换 | 2 | 裂痕、包装破损 |
| R6 | C_SPORTS 运动户外（新） | P015、P016 | 15 天 | 可退换 | 不可退换 | 3 | 裂痕、缺件、包装破损 |
| R7 | C_PET 宠物用品（新） | P017、P018 | 7 天 | 需人工 | 不可退换 | 2 | 包装破损、无明显破损 |

> E02 保留：C_DIGITAL（P007、P008）、C_FRESH（P009、P010）仍无规则，原 20 条标注里的 4 条 E02 不变。w4 追加订单 O20261221021–O20261228028 共 8 笔，覆盖 R4–R7 窗口内/超窗/边界。

## 三、一键复跑

```bash
cd ~/test/zmt/work/work4/pi
python3 graph/seed/check_seed.py                      # 10/10 PASS（9/18/7/7/17/28）
python3 graph/init_graph.py --reset                   # 86 节点 / 77 关系 / 孤立 0 / 订单 28
python3 graph/verify_week2.py --json docs/verify_week2.json   # 16/16 PASS
python3 graph/retrieval.py --self-test                # 10/10 PASS
python3 eval/path_check.py --out-dir eval/w4          # 原 20 条路径 20/20
python3 eval/w3/boundary_cases.py --out /tmp/b.md     # w3 边界回归 12/12
python3 eval/w4/cluster_check.py --out-dir eval/w4    # 24/24 PASS（七簇 + 回归 + 7 簇边界）
python3 eval/w4/render_7clusters.py                   # 七簇布局图
python3 eval/w4/scenario_catalog.py                   # 8 条新增场景建议
python3 eval/a2_acceptance_demo.py                    # 10/10 PASS
python3 graph/baseline/build_index.py && python3 graph/baseline/run_tasks.py  # 17 chunk；7/16、11/16、0.5177
```

> 依赖说明：验证/建图/检索脚本只需 `neo4j==5.28.8` + `python-dotenv==1.2.4`；`eval/w4/render_7clusters.py` 需 `matplotlib`，交付件生成脚本 `tools/build_w4_xlsx.py` 需 `openpyxl`，报告 docx 生成需 `python-docx`（均为制作交付件用的可选工具，不在运行时依赖里）。

## 四、关键口径变化

- 数据规模：48/43 → **86/77**（追加 4 簇 30 个结构节点、4 条结构关系组 + 8 订单）。
- 纯向量基线：chunk 7 → 17；同批 20 条旧任务 hit@1 9/16→7/16、hit@5 12/16→11/16、MRR 0.6187→0.5177（预期稀释，w3 历史数字在 `eval/before|after`）。
- 四字段、跳数口径、枚举、ID 前缀规则、schema、5 条 Cypher 与 `retrieval.py`：**全部未改**，C/D/E 零改代码。
- 版本：A 侧 **1.3**（数据变更 + 新增验证脚本）；字段级补登见 `docs/changelog.md`。
