# w4「在现有库追加」实测记录（增量，不带 --reset）

> 时间：2026-12-22 14:31（本机容器 `neo4j-zmt`，Neo4j 5.26 community）
> 初始状态：w3 口径 48 节点 / 43 关系（7 标准 + 20 订单）
> 操作：不清理数据库，直接执行 `python3 graph/init_graph.py`（增量追加模式），把 w4 的 6 张种子表以 MERGE 方式灌入现有库。

## 关键日志（真实执行）

```
14:31:20 INFO    ==== init_graph 开始 ====
14:31:22 INFO    schema 已应用：5 条语句（约束 + 索引）
14:31:23 INFO    灌入 categories.csv    9 行
14:31:23 INFO    灌入 products.csv     18 行
14:31:23 INFO    灌入 rules.csv         7 行
14:31:24 INFO    灌入 windows.csv       7 行
14:31:24 INFO    灌入 standards.csv    17 行
14:31:24 INFO    灌入 orders.csv       28 行（含时区 pay_time）
14:31:26 INFO    节点计数：{'Order': 28, 'Standard': 17, 'Window': 7, 'Rule': 7, 'Category': 9, 'Product': 18}
14:31:26 INFO    关系计数：{'BelongsTo': 18, 'AppliesTo': 7, 'HasWindow': 7, 'HasStandard': 17, 'RefersTo': 28}
14:31:26 INFO    孤立节点：0（要求 0）
14:31:26 INFO    订单：28 笔，悬空外键 0，缺时区 pay_time 0
14:31:26 INFO    规则缺口：窗口 [] / 标准 []
14:31:26 INFO    报告已写入：docs/graph_report.md
14:31:26 INFO    ==== init_graph 完成，耗时 5.5 s ====
```

## 结果与说明

- 增量执行模式下脚本**没有**调用 `reset_graph()`（日志无“--reset：将删除/共删除”行），旧 48 个节点保留，MERGE 追加新 4 品类 / 8 商品 / 4 规则 / 4 窗口 / 10 标准 / 8 订单后达到 **86 节点 / 77 关系**。
- 随后 `python3 graph/init_graph.py --reset` 连跑两次，结果均为 86/77、孤立 0、订单 28、外键 0、缺时区 0，验证幂等。
- `python3 graph/verify_week2.py --json docs/verify_week2.json` → 16/16 PASS（86/77）；`eval/w4/cluster_check.py` → 24/24 PASS。
- 目录状态证明：增量方式与重建方式得到的 86/77 完全一致；原始 w3 订单号与商品 ID（P001–P010）在增量前后都保留（见 `graph/seed/orders.csv` 前 20 行未改）。
