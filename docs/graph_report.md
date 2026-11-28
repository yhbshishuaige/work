# 图谱初始化与完整性报告（第 1 周 A-4）

> 本文件由 `graph/init_graph.py --report` 生成，数字取自本次真实执行，请勿手改；重跑脚本会刷新。
> 生成时间：2026-11-28 13:06:55　|　耗时：1.2 s　|　Neo4j：5.26.34 community

## 1. 执行环境

| 项 | 值 |
| --- | --- |
| 连接地址 | `bolt://localhost:7687` |
| 数据库 | `neo4j` |
| 账号 | `neo4j`（口令来自 .env，代码与日志中不出现） |
| 本次执行模式 | reset（清库重建） |
| 建图命令 | `python graph/init_graph.py --reset` |
| 种子行数 | categories.csv 5 行, products.csv 10 行, rules.csv 3 行, windows.csv 3 行, standards.csv 9 行, orders.csv 3 行 |

## 2. 节点与关系计数

| 节点标签 | 数量 |
| --- | --- |
| Order | 3 |
| Standard | 9 |
| Window | 3 |
| Rule | 3 |
| Category | 5 |
| Product | 10 |

| 关系类型 | 数量 |
| --- | --- |
| BelongsTo | 10 |
| AppliesTo | 3 |
| HasWindow | 3 |
| HasStandard | 9 |
| RefersTo | 3 |

- 唯一约束：3/3（category_id_unique, product_id_unique, rule_id_unique）
- 检索索引：2/2（product_name_idx, standard_damage_type_idx）

## 3. 完整性校验

| 校验项 | 结果 | 判定 |
| --- | --- | --- |
| 孤立节点数 | 0 | PASS（必须为 0） |
| 3 条规则覆盖率 | 3/3 | PASS |
| 悬空关系 | 由 MERGE 前 MATCH 保证，缺失即报错退出 | PASS |

## 4. 各商品命中窗口数

| 商品编号 | 商品名 | 命中窗口数 | 命中规则 |
| --- | --- | --- | --- |
| P001 | 星海 X1 5G 手机 | 1 | R1 |
| P002 | 星海 X1 Pro 手机 | 1 | R1 |
| P003 | 云舟 14 轻薄本 | 0 | 无规则（E02 场景） |
| P004 | 云舟 Air 平板 | 0 | 无规则（E02 场景） |
| P005 | 沁风 5L 空气炸锅 | 1 | R2 |
| P006 | 沁风 4L 电饭煲 | 1 | R2 |
| P007 | 轻岚 三合一冲锋衣 | 1 | R3 |
| P008 | 轻岚 轻量跑鞋 | 1 | R3 |
| P009 | 鲜屿 车厘子礼盒 | 0 | 无规则（E02 场景） |
| P010 | 鲜屿 大闸蟹礼券 | 0 | 无规则（E02 场景） |

（C_DIGITAL、C_FRESH 两个品类暂无规则，P003、P004、P009、P010 命中窗口 0，正是接口错误码 E02「无匹配规则」的复现样本。）

## 5. 三条规则路径抽样（q_rule_1 实跑）

`path_nodes` 为 `array<string>`，元素格式 `Type:id`（接口契约 v1.0 §3）；下表"窗口"列为路径末节点。

| 商品 | hops | rule_ids | 窗口节点 | 路径 |
| --- | --- | --- | --- | --- |
| P001 | 3 | R1 | `Window:W_R1` | `Product:P001 -[:BelongsTo]-> Category:C_MOBILE -[:AppliesTo]-> Rule:R1 -[:HasWindow]-> Window:W_R1` |
| P005 | 3 | R2 | `Window:W_R2` | `Product:P005 -[:BelongsTo]-> Category:C_APPLIANCE -[:AppliesTo]-> Rule:R2 -[:HasWindow]-> Window:W_R2` |
| P007 | 3 | R3 | `Window:W_R3` | `Product:P007 -[:BelongsTo]-> Category:C_CLOTHING -[:AppliesTo]-> Rule:R3 -[:HasWindow]-> Window:W_R3` |

## 6. 截图（验收要求 3 张，已就位 3/3）

| 序号 | 截图内容 | 文件 | 状态 |
| --- | --- | --- | --- |
| 1 | `CALL db.schema.visualization()` 的 6 节点 5 关系图 | `docs/screenshots/graph_visualization_20261128.png` | 已完成 |
| 2 | 节点/关系计数查询结果（与第 2 节数字一致） | `docs/screenshots/graph_counts_20261128.png` | 已完成 |
| 3 | 本脚本日志（终端或 `graph/logs/init_*.log`） | `docs/screenshots/graph_init_log_20261128.png` | 已完成 |

补图要求：截图需含窗口标题或系统时间，能看出是本机真实运行；不使用聊天记录截图。
