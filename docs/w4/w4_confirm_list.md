# w4 待确认清单（A 侧，2026-12-22）

> 本周只列 w4 新增事项；w1–w3 历史条目见 `confirm_list.md` 与 `docs/w3_confirm_list.md`。
> 原则：跨模块口径分歧只记录并反馈，A 不擅自改他人字段或 D 的正式标注。

| 编号 | 事项 | 现状 / A 侧口径 | 请谁定 | 建议 / 不确认会怎样 | 回复 |
| --- | --- | --- | --- | --- | --- |
| W4-01 | 七簇新增品类/规则口径 | 新增 4 品类：C_BEAUTY（R4 7 天可退换）、C_HOME（R5 15 天不可退换）、C_SPORTS（R6 15 天可退换）、C_PET（R7 7 天需人工）；8 商品 P011–P018；10 标准；8 订单。旧 P001–P010 / R1–R3 / 4 条 E02 完全不动 | 组长 + D | 请确认新规则业务口径；确认后 C/E 拉 seed 重建即可演示，无需改代码 | |
| W4-02 | 8 条新增场景建议 | `eval/w4/w4_scenario_tasks_proposal.json`（NOT Gold）：2 条/新增簇，字段对齐 tasks.json，含补图说明；A 未改 `eval/input/tasks.json` | D（复核）+ 组长 | 若并入正式评测集，请 D 按正式 task_id 命名并复核 gold；不并入则仅作演示样例 | |
| W4-03 | B 补图 8 张与商品对齐 | 建议文件名 `w4_001.png`–`w4_008.png`，对应 P011–P018 与 4 新品类场景；每张带明确破损类型（见 `docs/w4/scenario_catalog.md`） | B（郭永亮） | 补图后可用前端端到端演示 4 个新簇；图与商品/订单能一一对上 | |
| W4-04 | C/E 同步重建 | 规模 48/43 → 86/77；四字段/跳数/枚举/查询未变；不重建会缺新品类规则 | C / E | 群里通知 `git pull && python3 graph/init_graph.py --reset`；容器 `deploy/init_data.py --wait 180 --reset` | |
| W4-05 | 向量基线指标变化 | 17 chunk 口径：hit@1 7/16、hit@5 11/16、MRR 0.5177；w3 7 chunk 历史为 9/16、12/16、0.6187（保留在 `eval/before|after`） | D（报告引用） | 引用时必须写清 chunk 口径，不可把 w3 与 w4 数字混算；两分支共用 w4 数据 | |
| W4-06 | 报告整改 #6 变更补登 | 已在 `docs/changelog.md` 补登 1.1.1 品类/商品重编号、`outside_window_decision` 列新增与 w4 1.3 变更 | 组长 / D 验收 | 报告 5.3 的记账问题闭环；如格式需并入主报告请直接引用 | |
| W4-07 | 是否给 C_DIGITAL / C_FRESH 补规则 | w4 未补，仍作 4 条 E02 样本；新增规则全部落在新品类 | 组长 | 补了会改变 E02 分布与 20 条 gold_path，属 1.x 数据变更，建议保留现状到答辩 | |
| W4-08 | 最终图谱布局与截图 | 七簇图 `docs/screenshots/w4_graph_7clusters.png`（真实 Neo4j 数据渲染）已交付，并按主库 7 个固定目录落位 | 组长 / E（统一主库） | 若主库需要交互式截图或统一配色，可现场用 `eval/w4/render_7clusters.py` 重生成；数据与图一致 | |
