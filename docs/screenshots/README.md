# 验收截图索引

截图是"当周汇报"用的证据，不是最终交付图；项目收尾时会统一重拍（数据口径以 `docs/graph_report.md` 为准）。

| 文件 | 周次 | 拍摄时间 | 当时口径 | 内容 |
| --- | --- | --- | --- | --- |
| `graph_visualization_20261128.png` | w1 | 2026-11-28 12:36 | 33 节点 / 28 关系（9 标准 + 3 订单） | `CALL db.schema.visualization()`，6 节点 5 关系 |
| `graph_counts_20261128.png` | w1 | 2026-11-28 12:36 | 同上 | 节点计数表格 |
| `graph_init_log_20261128.png` | w1 | 2026-11-28 12:37 | 同上 | `init_graph.py --reset` 终端日志（1.3 s） |
| `graph_visualization_20261206.png` | w2 | 2026-12-06 10:59 | 40 节点 / 35 关系（9 标准 + 10 订单） | 可视化（含 `datetime()` 采集时间） |
| `graph_counts_20261206.png` | w2 | 2026-12-06 11:00 | 同上 | 计数汇总（节点 40 / 关系 35） |
| `graph_init_log_20261206.png` | w2 | 2026-12-06 11:21 | 同上 | `init_graph.py --reset` 终端日志 |

| `w4_graph_7clusters.png` | w4 | 2026-12-22 | 86 节点 / 77 关系（7 规则簇 + E02） | 七簇完整链路布局图（真实 Neo4j 查询渲染，4×2 面板） |
| `w4_counts_terminal.png` | w4 | 2026-12-22 | 同上 | `verify_week2.py` 终端输出（16/16 PASS，86/77） |
| `w4_cluster_check_terminal.png` | w4 | 2026-12-22 | 同上 | `eval/w4/cluster_check.py` 终端输出（24/24 PASS） |

## 与当前数据口径的关系

当前口径（w4 七簇）为 **86 节点 / 77 关系**（9 品类 / 18 商品 / 7 规则 / 7 窗口 / 17 标准 / 28 订单）。w1（33/28）、w2（40/35、38/33）、w3（48/43）截图均为当周历史口径，与当前不一致属正常；现场核验以 `python graph/verify_week2.py` 实时输出为准。

## 重拍规范（收尾时）

- 命名：`graph_<内容>_<日期>.png`；
- 必须含系统时间或窗口标题；计数截图建议用 Table 视图把 `datetime() AS captured_at` 列显示出来；
- 三张：可视化、计数、`init_graph.py --reset` 日志。
