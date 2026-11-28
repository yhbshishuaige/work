# 第 1 周自查表 · A（图谱与数据工程）

日期：2026-11-28（2026-11-29 按接口契约 v1.0 修订）　|　分支：`dev-A` → 已推送到个人仓库 `main`
接口基准：《接口契约文档 v1.0》（D，2026-11-29 冻结）
仓库：`https://github.com/yhbshishuaige/work`（公开，提交信息统一带 `[A]` 署名）
> **角色代号说明**（对应《分工说明总览表_调整版》）：**A** 图谱与数据工程 ｜ **B** 多模态感知 ｜ **C** 编排与工具层 ｜ **D** 评测与归因 ｜ **E** 部署与可观测性 ｜ **F** 集成与交付（D、F 为同一人）；**组长** 为分工表外的统筹角色。全文以代号指代成员。
> 文件名按验收清单 X-1 要求保留姓名拼音，正文以代号 A 指称本人。

## ① 已完成（逐项列编号与文件路径）

| 编号 | 交付物 | 文件 | 完成状态与证据 |
| --- | --- | --- | --- |
| A-1 | 图谱 Schema | `graph/schema.cypher`、`graph/neo4j_schema.md` | 6 类节点 / 5 类关系 / 3 唯一约束 / 2 索引；空库执行零报错；`CALL db.schema.visualization()` 返回 6 节点 5 关系；md 表格按节点类型逐属性列出（29 个属性），与库内 `keys(n)` 实测一致 |
| A-2 | 种子数据 | `graph/seed/categories.csv`(5)、`products.csv`(10)、`rules.csv`(3)、`windows.csv`(3)、`standards.csv`(9)、可选 `orders.csv`(3)、`graph/seed/check_seed.py` | `python check_seed.py` 输出 `10 项通过，0 项失败 → PASS`，退出码 0；故意改坏枚举/行数/外键后分别被第 4、6、7 项抓到并返回 1 |
| A-3 | 三条 Cypher 查询 | `graph/queries/q_rule_1.cypher`、`q_rule_2.cypher`、`q_rule_3.cypher`、`query_notes.md` | 全部走 `$product_id`（q2/q3 另接 `$damage_type`），无硬编码商品 ID；返回四字段 `path_nodes / path_rels / hops / rule_ids`；按契约 v1.0 §3 把 `path_nodes` 改为 `array<string>`（`Type:id`），脚本断言 `len(path_rels) == len(path_nodes) - 1 == hops` 全部通过；不存在商品返回 0 行不报错；连跑两次结果一致；`query_notes.md` 附 3 段真实输出与 11 条实测记录 |
| A-4 | 一键建图 + 完整性报告 | `graph/init_graph.py`、`graph/requirements.txt`、`docs/graph_report.md`、`docs/screenshots/` 3 张 | `--reset` 全流程 0.6～2.8 秒（上限 3 分钟）；连跑两次计数不变（幂等）；孤立节点 0；报告数字由脚本实查生成；截图 3 张已入库，报告第 6 节自动检测并显示"已就位 3/3"；口令只从 `.env` 读 |
| X-1 | 仓库规范 | `README.md`、`Q&A.md`、`confirm_list.md`、`.gitignore`、`requirements.txt`、`.env`、本文件 | 已推送到个人公开仓库，提交信息带 `[A]`；`README.md` 为接手指南（背景→跑通→验收→故障）；`Q&A.md` 收录 26 条高频问答（含演示口令与改口令方法）；`confirm_list.md` 是发给其他 4 人的口径清单 |

## ② 未完成（写清卡在哪一步）

1. **契约 v1.0 的"已读确认"截图未提交**。需在群里回"已读 v1.0"后截图到 `docs/week1_acceptance/read_yanghaobo.png`。
2. **契约字段缺"是否人为"的判定依据，v1.1 未定**。契约 §3 四字段里没有 `is_non_human` / `threshold`，`path_nodes` 只能给出 `Standard:S_R1_crack`，破损类型可从 slug 反解、**非人为标记反解不出来**，`decide` 因此判不准"人为破损不该退换"。已在 `query_notes.md` §9 提两个补法（v1.1 加 `rule_evidence`，或 `standard_id` 带 `_nh0/_nh1`），等D定；在此之前 `decide` 只能粗判。
3. **团队统一仓库尚未建立**。目前成果推在个人公开仓库，等组长建好统一仓库后按同级目录拷入（`graph/`、`docs/`、根目录 4 个文档与 `.env`），目录结构不需要改。
4. **纯向量 RAG 基线库（第 2 周新增职责）未开工**。本周不在交付范围，仅完成规则切片的字段准备（`rules.csv` + `standards.csv` 可直接拼成规则文本块）。

## ③ 卡在等谁（点名到人、写明需要什么）

详见 `confirm_list.md`，这里只列会卡住 A 的：

| 等谁 | 需要什么（对应 confirm_list 编号） | 影响 |
| --- | --- | --- |
| D | `D-07` 是否采纳 v1.1 的 `rule_evidence`；`D-02` `gold_hops` 按 A-3 实跑值标注；`D-05` 无规则样本固定为 `需人工` | 决定 A 侧要不要在第 2 周改 `standard_id` 生成规则并重灌数据 |
| C | `C-01`~`C-05`：`path_nodes` 按 `list[str]` 声明、`hops` 用 `int`、空结果映射 `E02`；`C-08` 裁决需要窗口天数时怎么取 | 字段不一致会导致第 2 周联调取不到值 |
| B | `B-01` 5 值枚举逐字；`B-02` 多标签把最严重的放第 0 位（我按单值查） | 多标签取错会导致命中错标准，被判成"模态未融合" |
| E | `E-01`/`E-02`：容器内用 `bolt://neo4j:7687`、日志落 `deploy/logs/`（`--log-dir`） | 影响第 4 周一键部署的灌数调用 |
| 组长 | `S-01` `orders.csv` 是否计入 A-2；`S-02` 公开仓库里放演示口令是否接受；`S-05` 第 2 周是否把规则补到 5 套 | 不确认可能被判"交付物清单外文件"或一致性退回 |

## ④ 下周风险（最担心的 1–2 件事）

1. **契约 v1.1 若给 `state` 加字段，A 侧要跟着改。** v1.0 四字段装不下"是否人为/阈值"，若采纳 `rule_evidence`，A 的 3 个查询要加返回字段、C 的 `state.py` 要加字段、D 的 `gold_conditions` 要能对上；若改 `standard_id` 编码，则要重灌数据并通知 E 的 `init_data.py`。第 2 周联调前得定死，否则失败归因会把"规则判错"算成"模态未融合"。
2. **3 套规则撑不起 20 条评测样本的覆盖面。** 5 个品类里有 2 个（`C_DIGITAL`、`C_FRESH`）没有规则，10 个商品里 4 个查不到规则（P003/P004/P009/P010）。若 D 按"5 品类 × 3 答案"均匀标注，会出现大量"无匹配规则"样本，失败分布被 E02 拉偏，看不出图谱路径错误与多跳断裂。建议第 2 周补到 5 套规则（或明确评测集只取 3 个有规则品类），需在周一例会上定。
3. 次要风险：纯向量 RAG 基线库与 D 的评测脚本共用同一批 `tasks.json`，但切片粒度、top-k、embedding 模型都没定；若第 2 周不定口径，第 3 周对照实验的"平均跳数/召回块数"指标会返工。
