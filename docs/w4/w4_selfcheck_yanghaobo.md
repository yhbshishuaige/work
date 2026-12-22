# 第 4 周自查表（A：图谱与数据工程）　2026-12-22

> 工作目录：`work/work4/pi`（交付快照）｜代码仓库：`work/work1_pi`（唯一真源）
> 环境：本机 Neo4j 容器 `neo4j-zmt`（bolt://localhost:7687），Python 3.10 宿主 / 3.11 容器
> 当前口径：**w4 七簇 86 节点 / 77 关系**（结构 58 + 订单 28）

## 1. 已完成（对照《12.21-12.22 分工》A 侧）

| 要求 | 产物 | 实测 |
| --- | --- | --- |
| 扩充判定场景（商品规则） | `graph/seed/*.csv`（6 张表） | 追加 4 品类 / 8 商品 / 4 规则 / 4 窗口 / 10 标准 / 8 订单 → 9/18/7/7/17/28；check_seed 10/10 PASS |
| 图谱在现有库追加，结构一致 | `graph/init_graph.py`、`docs/w4/incremental_append.md` | 从 w3 48/43 不带 `--reset` 增量追加到 86/77，旧节点未删；`--reset` 两次幂等 86/77；schema/约束/索引/关系方向未改 |
| 保证查询语句正常跑 | `eval/w4/cluster_check.py|md|json` | **24/24 PASS**：q_rule_1 14 有规则+4 E02、q_rule_2 17/17 标准覆盖、q_rule_3 全展开、q_window/q_evidence 7 规则 17 标准；7 簇边界 14/14 |
| 最终图表 7 簇完整正常链路 | `docs/screenshots/w4_graph_7clusters.png`、`docs/w4/graph_7clusters.json` | 4×2 面板：R1–R7 七簇完整链路 + E02 对照；真实 Neo4j 查询渲染 |
| 给 B/D 的新场景对齐 | `eval/w4/w4_scenario_tasks_proposal.json`、`docs/w4/scenario_catalog.md` | 8 条建议（2 条/新增簇）：5 条 4 跳/3 跳窗口内按规则、3 条超窗 3 跳；未改 D 正式标注 |
| 原 20 条标注不回归 | `eval/w4/path_check.*`、`eval/w3/boundary_cases.py` | 路径核验 20/20（hops 分布 4:8/3:8/0:4 不变）；E02 4/4 保持；边界 12/12 |
| 报告整改 #6 补登 | `docs/changelog.md` | 补登品类/商品重编号、outside_window_decision 列、w4 1.3 变更 |
| 交付件 / 文档 | `w4杨昊博图谱与数据工程1.3.xlsx`、`第四周报告_w4杨昊博.docx`、`W4_README.md` | 十页 xlsx（嵌入 3 张 w4 图）+ 报告 + 自查 + 待确认 8 项 |

## 2. 未做 / 卡在谁

| 事项 | 卡谁 | 说明 |
| --- | --- | --- |
| 8 条新增场景建议并入正式评测集 | D（何普欣）/ 组长 | A 只提供提案（NOT Gold），不改 `eval/input/tasks.json` |
| 新品类 8 张场景图 | B（郭永亮） | 分工是 B 配合补图；补图说明已按 w4_001–w4_008 写好 |
| 前端演示新增簇 | C/E | 需 C/E 拉新 seed 重建（86/77）并确认前端订单选择/示例值可填新订单 |
| 统一主库合并 | 组长 / E | A 侧按既有目录结构落位，可直接拷入 |
| C/E 超窗裁决口径会签（W3-03） | D | 历史遗留，不属 w4 新增；A 侧字段与 3 跳实现已就位 |

## 3. 风险

1. **旧库不重建会缺新簇**：C/E 本地若仍停留在 w3 48/43，新订单/新商品会查不到；拉取后执行 `python3 graph/init_graph.py --reset` 一条即可。
2. **向量基线数字口径**：w4 扩到 17 chunk 后，旧 20 条任务指标为 7/16、11/16、0.5177，低于 w3 的 9/16、12/16、0.6187；报告中引用必须写明口径，w3 数字仅作历史留档。
3. **D 正式标注尚未包含新场景**：若答辩要演示 4 个新簇，需确认用 A 提案的 8 条还是只演示图谱路径；不要直接覆盖组长/D 的 tasks.json。
4. **E02 不能误补规则**：给 C_DIGITAL/C_FRESH 补规则会让原 4 条 E02 标注和 20/20 路径核验失效，须组长/D 明确同意。

## 4. 一键复跑（全套）

```bash
cd ~/test/zmt/work/work4/pi
python3 graph/seed/check_seed.py
python3 graph/init_graph.py --reset --log-dir /tmp/w4logs
python3 graph/verify_week2.py --json docs/verify_week2.json
python3 graph/retrieval.py --self-test
python3 eval/path_check.py --out-dir eval/w4
python3 eval/w3/boundary_cases.py --out /tmp/w4_boundary.md
python3 eval/w4/cluster_check.py --out-dir eval/w4
python3 eval/w4/render_7clusters.py
python3 eval/w4/scenario_catalog.py
python3 eval/a2_acceptance_demo.py
python3 graph/baseline/build_index.py && python3 graph/baseline/run_tasks.py
```

预期：check_seed 10/10；init 86/77 孤立 0 订单 28；verify 16/16；自测 10/10；path_check 20/20；w3 边界 12/12；cluster_check 24/24；a2 demo 10/10；基线 17 chunk（hit@1 7/16、hit@5 11/16、MRR 0.5177）。
