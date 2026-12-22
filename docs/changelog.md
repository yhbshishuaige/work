# 图谱与数据工程变更记录（A 侧 changelog）

> 用途：回应《项目整合报告（初稿 v0.9）》5.3 / 整改清单 #6——A 侧此前口头称“未改任何查询与接口”，但实际在 w2 按标注对齐时改过 `rules.csv` 列结构、品类 ID 与商品重编号，按契约 §8.5 应补登字段级变更记录。
> 维护人：A（图谱与数据工程）　|　最近更新：2026-12-22（w4 七簇）
> 口径：版本号 `2.0` 下游必须改代码 / `1.x` 加功能或数据变更（接口不变）/ `1.0.1` 仅修 bug。

## 1. 逐版本变更（含字段级补登）

| 版本 | 日期 | 周次 | 变更内容 | 是否影响下游代码 | 证据 / 备注 |
| --- | --- | --- | --- | --- | --- |
| 1.0 | 2026-11-28 | w1 | 建立 Schema、5 品类 / 10 商品 / 3 套规则 / 9 标准 / 3 订单；5 条 Cypher；一键建图 | 首次交付 | 33 节点 / 28 关系（历史） |
| 1.0.1 | 2026-11-29 | w1 | `path_nodes` 改为 `array<string>`，元素 `Type:id` | C/D 按字符串解析 | 契约 v1.0 |
| 1.1 | 2026-12-06 | w2 | 检索节点 `retrieve/retrieve_path/graph_retrieve`；新增 `rule_evidence`（v1.1 §8.1）；订单 3→10；基线库；容器初始化；路径核验脚本 | 新增可选字段，四字段不变 | 38/33（历史） |
| 1.1.1 | 2026-12-06 | w2 对齐 | **补登项 ①「品类与商品重编号」**：品类 `C_CLOTHING` → `C_APPAREL`；P003/P004 笔记本/平板 → 空调/洗衣机（`C_APPLIANCE`）；P005/P006 空气炸锅/电饭煲 → 卫衣/夹克（`C_APPAREL`）。<br>**补登项 ②「新增字段列」**：`rules.csv` 新增 `outside_window_decision` 列（6 列），落库为 `Rule.outside_window_decision`（必填，3 值枚举），`q_window.cypher` 一并返回。<br>**补登项 ③「枚举/ID 规范」**：`standard_id` slug `package` → `pkg`（`S_R1_pkg`）；标准 9 → 7 条（按规则条款裁剪，R2 仅 1 条）；`C_DIGITAL`/`C_FRESH` 保留无规则 E02。 | **是**（新增 Rule 字段列；C 的 decide 须改为读 `outside_window_decision`，见 W3-03；商品/品类 ID 重排影响 B 图集对齐） | 20 条路径核验 9/20 → 20/20；本项即报告整改 #6 所指漏报 |
| 1.2 | 2026-12-09 | w3 | 订单快照按标注对齐：`orders.csv` 10 笔 → 20 笔（订单号取 tasks.json；`t_006` 签收 7 天）；期望值 38/33 → 48/43；新增三态归因、边界 12 例、修复前后同批复测、4 张 w3 截图 | 数据变更；四字段/跳数/枚举/ID/查询不变，C/D/E 零改代码 | 48/43（历史）；`eval/before|after/` |
| 1.2（文档） | 2026-12-13 | w3 | README/Q&A/口径清单更新到 w3；`docs/w3_response_to_d.md` | 仅文档 | — |
| **1.3** | **2026-12-22** | **w4** | **七簇场景扩充**：在现有库**追加** 4 品类（`C_BEAUTY` / `C_HOME` / `C_SPORTS` / `C_PET`）、8 商品（P011–P018）、4 规则（R4–R7）、4 窗口（W_R4–W_R7）、10 标准、8 订单（O20261221021–O20261228028）→ **86 节点 / 77 关系**。<br>新增 `eval/w4/{cluster_check,render_7clusters,scenario_catalog}.py`、七簇布局图、8 条新增场景建议、w4 xlsx/docx 证据。<br>既有 P001–P010、R1–R3、20 笔标注订单、4 条 E02 与 5 条 Cypher 全部不变。 | **否**（数据追加 + 新增验证脚本；四字段/跳数/枚举/ID/查询零改动） | `eval/w4/cluster_check.py` 24/24 PASS；`docs/screenshots/w4_graph_7clusters.png` |

## 2. 字段级变更清单（供契约 §8.5 会签核对）

| 变更 | 版本 | 影响对象 | 说明 |
| --- | --- | --- | --- |
| `path_nodes` 类型 string → array\<string\>（`Type:id`） | 1.0.1 | C/D | 已同步 README §3 / query_notes / tasks.json |
| 新增 `rule_evidence = {standard_id, damage_type, is_non_human, threshold}` | 1.1 | C/D | 3 跳时为 null；窗口外优先取 `outside_window_decision`（契约 v1.2 措辞，W3-03） |
| 新增 `Rule.outside_window_decision` 字段与 `rules.csv` 第 6 列 | 1.1.1 | C/E | 值域 3 值；w4 起 7 条规则均为 `不可退换`；`q_window.cypher` 返回 |
| 品类 ID：`C_CLOTHING` → `C_APPAREL`；新增 w4 4 品类 | 1.1.1 / 1.3 | B/C/D | 旧标注与图集需按代号映射；w4 不改旧品类 |
| 商品重编号：P003–P006 品类归属调整；w4 追加 P011–P018 | 1.1.1 / 1.3 | B/D | 旧 P001–P010 名称/品类自 1.1.1 起冻结，w4 不改 |
| 标准 ID slug：`package` → `pkg`；标准 9 → 7 → 17 条 | 1.1.1 / 1.3 | C/D | slug 固定：crack/stain/missing/pkg/none |
| 订单 3 → 10 → 20 → 28 笔 | 1.1 / 1.2 / 1.3 | C/E/D | 前 20 笔订单号与 tasks.json 一致；w4 追加 8 笔新簇订单 |
| 节点/关系规模：33/28 → 38/33 → 48/43 → **86/77** | 全版本 | 验收/容器 | 公式：节点 = 58 结构 + N 订单；关系 = 49 + N；w4 N=28 |

## 3. 沿用的冻结口径（w4 未改）

- 四字段：`path_nodes` / `path_rels` / `hops` / `rule_ids`，名与类型不变；`path_nodes` 元素 `Type:id`。
- 跳数：窗口外或标准未覆盖 = 3；窗口内命中标准 = 4；查不到规则 = 0 + `error=E02`；不变量 `节点数 = hops+1`、`len(path_rels)=hops`。
- 枚举：`damage_type` 5 值（裂痕/污渍/缺件/包装破损/无明显破损）；`decision` 与 `outside_window_decision` 3 值（可退换/不可退换/需人工），逐字。
- 关系方向：`BelongsTo` / `AppliesTo` / `HasWindow` / `HasStandard` / `RefersTo` 5 类 UpperCamel。
- 判定优先级：1) error 非空→需人工；2) signed_days > window.days → 取 `outside_window_decision`；3) 窗口内且 `rule_evidence` 非空 → 按标准/Rule.decision；4) 窗口内证据 null → 需人工。
