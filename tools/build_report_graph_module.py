#!/usr/bin/env python3
"""生成《整合报告·图谱与数据工程模块》Word 稿与 Markdown 稿（角色 A，2026-12-23）。"""
from __future__ import annotations
import csv, json
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "graph" / "seed"
OUT_DOCX = ROOT / "报告图谱模块_杨昊博_20261223.docx"
OUT_MD = ROOT / "docs" / "report" / "graph_module_w4.md"


def read_csv(name):
    with (SEED / name).open(encoding="utf-8", newline="") as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


cats = read_csv("categories.csv")
prods = read_csv("products.csv")
rules = read_csv("rules.csv")
windows = read_csv("windows.csv")
standards = read_csv("standards.csv")
orders = read_csv("orders.csv")
cc = json.loads((ROOT / "eval/w4/cluster_check.json").read_text(encoding="utf-8"))
bl = json.loads((ROOT / "eval/vector_baseline_summary.json").read_text(encoding="utf-8"))

# ---------- Markdown ----------
md = f"""# 图谱与数据工程模块（角色 A）

> 供《多模态电商售后 GraphRAG 智能体》整合报告直接并入/替换原 3.1 节及涉及 A 侧数字的段落。
> 口径：2026-12-23，w4 七簇版；当前 **86 节点 / 77 关系**（结构 58 + 订单 28）；接口四字段、跳数、枚举、ID 与 5 条 Cypher 未变。

## 1　模块定位与不可替代性

售后能否退换由“商品 → 品类 → 规则 → 时间窗口 / 破损标准”共同决定。若把这套规则写成 if-else，既无法解释判决依据，也无法在改政策时只改数据、不改代码，更无法把一次失败定位到“错在哪一跳”。因此图谱与数据工程（A）的职责是把规则、窗口与标准做成可查询、可比对、可追溯的路径载体，为编排层的 `graph_retrieve` 与 `decide` 提供结构化证据。

缺了这一模块，规则与窗口没有数据载体，`decide` 只能硬编码业务结论，“依据可查”与“按跳归因”都不成立。A 侧只负责数据层：Neo4j Schema、种子数据、Cypher 路径查询、检索节点、完整性校验与容器内初始化；不写 B/C/D/E 的业务代码，跨模块口径分歧只记录并反馈。

## 2　图谱数据模型

图谱保持 w1 定稿的 **6 类节点、31 个属性、5 类关系、3 个唯一约束、2 个检索索引**；w2–w4 只扩充或对齐数据，结构与关系方向未改。

| 节点 | 关键属性 | 唯一约束 / 索引 |
| --- | --- | --- |
| Product | product_id、name、category_id、brand、price、status | 唯一约束 product_id_unique；索引 product_name_idx |
| Category | category_id、name、level、parent_category_id | 唯一约束 category_id_unique |
| Rule | rule_id、rule_name、category_id、decision、priority、outside_window_decision | 唯一约束 rule_id_unique |
| Window | window_id、days、start_from、rule_id | window_id = W_&lt;rule_id&gt; |
| Standard | standard_id、damage_type、is_non_human、threshold、rule_id | standard_id = S_&lt;rule_id&gt;_&lt;slug&gt;；索引 standard_damage_type_idx |
| Order | order_id、product_id、signed_date、pay_time、buyer_id、status | 订单指向商品外键 |

| 起点 | 关系 | 终点 | 含义 | 跳数 |
| --- | --- | --- | --- | --- |
| Product | BelongsTo | Category | 商品属于品类 | 第 1 跳 |
| Category | AppliesTo | Rule | 品类适用规则 | 第 2 跳 |
| Rule | HasWindow | Window | 规则包含时间窗口 | 第 3 跳 |
| Rule | HasStandard | Standard | 规则包含破损标准 | 第 4 跳（起点是 Rule） |
| Order | RefersTo | Product | 订单指向商品 | 不参与规则路径 |

**冻结枚举**：`damage_type` 只允许 `裂痕 / 污渍 / 缺件 / 包装破损 / 无明显破损` 5 值；`decision` 与 `outside_window_decision` 只允许 `可退换 / 不可退换 / 需人工` 3 值，全部逐字一致。**跳数口径**：商品→品类→规则→窗口记 3 跳（窗口外或标准未覆盖）；继续取标准记 4 跳（窗口内且命中标准）；查不到规则返回 0 跳 + `error=E02`。不变量：`节点数 = hops + 1`、`len(path_rels) = hops`。

## 3　种子数据与七簇场景扩充

w4 在现有库上**追加** 4 个品类、8 个商品、4 条规则、4 个窗口、10 条标准与 8 笔订单，形成七簇完整链路；原有 P001–P010、R1–R3、20 笔标注订单与 4 条 E02 样本保持不变。

**当前规模**：9 品类 / 18 商品 / 7 规则 / 7 窗口 / 17 标准 / 28 订单 → **86 节点 / 77 关系**（结构 58 = 18+9+7+7+17；关系 49 = 18+7+7+17，另加 28 条订单关系）。历史口径：w1 33/28、w2 定稿 38/33、w3 48/43。

| 簇 | 品类 | 商品 | 窗口 | Rule.decision（规则字段） | 窗外结论 | 标准（damage_type） |
| --- | --- | --- | --- | --- | --- | --- |
""" + "\n".join(
    f"| {c['rule_id']} | {c['category_id']} {c['category_name']} | {'、'.join(p['product_id'] for p in c['products'])} | "
    f"{c['window_days']} 天 | {c['decision']} | {c['outside_window_decision']} | {'、'.join(s['damage_type'] for s in c['standards'])}（{len(c['standards'])}） |"
    for c in cc["clusters"]
) + f"""

- **R1–R3** 沿用既有三簇（手机 / 家电 / 服饰）；**R4–R7** 为 w4 新增（美妆个护 / 家居日用 / 运动户外 / 宠物用品）。
- 表中 `Rule.decision` 与 `outside_window_decision` 是图谱规则字段，**不是 decide 的最终判决**；最终结论仍须由 C 按判定优先级、窗口天数、证据与人为因素执行。R4–R7 的规则字段值为 w4 提案口径，待组长 / D 确认（W4-01）；若需调整只改 `rules.csv` 对应一行并重灌。
- `C_DIGITAL`（P007/P008）与 `C_FRESH`（P009/P010）仍无规则，这是有意保留的 E02 对照（不参与 7 个规则簇）：原 20 条标注中的 4 条 E02 样本正依赖这两个无规则品类，若补规则会改变原标注的路径与 hops，需 D/组长会签。
- 订单：前 20 笔与 `eval/input/tasks.json` 的 20 个订单号逐条一致（`t_006` 签收 7 天边界）；w4 追加 `O20261221021`–`O20261228028` 8 笔，覆盖 R4–R7 的窗口内、超窗与边界当天（R4 第 7 天、R5 第 15 天）。
- **现有库追加**：在 w3 的 48/43 库上不带 `--reset` 直接执行 `init_graph.py`，脚本以 MERGE 灌入新种子，不删旧节点，实测达到 86/77；`--reset` 连跑两次结果一致（幂等）。结构、约束、索引、5 条 Cypher 均未改。
- **变更补登**：`docs/changelog.md` 补齐 w2 曾发生的品类/商品重编号与 `outside_window_decision` 列新增（回应整合报告 v0.9 5.3 的记账问题），并记录 w4 1.3 变更。

![图 1　七簇完整正常链路布局（真实 Neo4j 数据渲染，86 节点 / 77 关系）](../screenshots/w4_graph_7clusters.png)

## 4　路径查询与对外接口

A 侧向编排层提供 5 条 Cypher 模板与 1 个检索节点，对外只暴露契约固定的四字段。

| 文件 | 用途 | 参数 | 跳数 |
| --- | --- | --- | --- |
| q_rule_1.cypher | 商品→品类→规则→窗口（基线） | $product_id | 3 |
| q_rule_2.cypher | 追加一个破损标准（窗口内命中） | $product_id、$damage_type | 4 |
| q_rule_3.cypher | 窗口 + 全部标准（自适应） | $product_id、$damage_type（可空） | 3 或 4 |
| q_window.cypher | 窗口天数 + outside_window_decision | $rule_id | 辅助，不参与路径 |
| q_evidence.cypher | rule_evidence 四子字段 | $rule_id、$damage_type | 辅助，不参与路径 |

检索节点 `graph/retrieval.py` 提供 `retrieve()`（7 键，含 `error`）、`retrieve_path()`（6 键，供 C 的 `validate_path`）与 `graph_retrieve(state)`（契约 §4.3 的 state 入参出参）。字段口径：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| path_nodes | array&lt;string&gt; | 元素 `Type:id`，按访问顺序；长度 = hops+1 |
| path_rels | array&lt;string&gt; | 关系类型名，长度 = hops |
| hops | int | 3 / 4；查不到规则为 0 + E02 |
| rule_ids | array&lt;string&gt; | 升序，R1–R7 |
| category_id | string / null | 从路径回填 |
| rule_evidence | object / null | `{{standard_id, damage_type, is_non_human, threshold}}`；3 跳为 null |
| error | string / null | 商品不存在 / 品类无规则 / 缺窗口 → E02，四字段为空数组/0，不抛异常、不 500 |

**判定优先级（与 C 的约定）**：① `error` 非空 → 需人工；② `signed_days > window.days` → 取 `Rule.outside_window_decision`（图谱字段，禁止硬编码）；③ 窗口内且 `rule_evidence` 非空 → 按标准 / Rule.decision 判；④ 窗口内且证据为 null → 需人工。`is_non_human` 与 `threshold` 是规则属性/文字口径，不是本次实际成因；图谱层只负责给出可核验字段，不在数据层替 `decide` 下业务结论。

真实输出示例（本机 Neo4j 5.26，w4 口径）：

- `retrieve('P001', ['裂痕'], signed_days=3)` → 4 跳 `Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_crack`，`rule_evidence.standard_id=S_R1_crack`，`error=null`。
- `retrieve('P011', ['包装破损'], signed_days=7)`（w4 新增 R4 边界当天）→ 4 跳到 `Standard:S_R4_pkg`，`rule_ids=['R4']`，`error=null`。
- `retrieve('P011', ['包装破损'], signed_days=9)` → 3 跳只到 `Window:W_R4`，`rule_evidence=null`，窗口外结论由 `q_window` 给出（不可退换）。
- `retrieve('P007', ['裂痕'])`（C_DIGITAL 无规则）→ `path_nodes=[]`、`hops=0`、`error=E02`。

## 5　建图、增量追加与完整性校验

`graph/init_graph.py` 实现“等库就绪 → 可选清库 → 建 schema → 灌 6 张 CSV → 完整性校验 → 生成报告”。所有写入使用 MERGE，支持 `--reset`、`--verify-only`、`--wait` 与 `--log-dir`；`deploy/init_data.py` 与 `graph/docker-entrypoint.sh` 供容器 compose 在 Neo4j healthy 后自动初始化，口令只从 `.env` / 环境变量读取，日志与报告不打印口令。退出码统一为 0 成功 / 1 数据错误 / 2 连接失败。

- `graph/seed/check_seed.py`：静态 10 项校验（编码、表头、行数、主键、枚举、外键、规则覆盖、数值、订单日期与 `pay_time` 时区）。
- `graph/verify_week2.py`：库内 16 项校验（6 类节点计数、58+N / 49+N 合计、孤立节点 0、7 条规则窗口与标准覆盖 7/7、订单外键 0 悬空、`pay_time` 含时区、3 约束 2 索引、两次读一致）。
- 增量追加证据：`docs/w4/incremental_append.md`（w3 48/43 → w4 86/77，未删除旧节点）；`docs/graph_report.md` 与 `docs/verify_week2.json` 均为脚本生成产物，不手改数字。

## 6　实测结果与问题归因

| 验证项 | 实测结果 |
| --- | --- |
| check_seed.py（静态 10 项） | 10/10 PASS（9 品类 / 18 商品 / 7 规则 / 7 窗口 / 17 标准 / 28 订单） |
| init_graph.py --reset（两次） | 86 节点 / 77 关系 / 孤立 0 / 订单 28 / 外键 0 / 缺时区 0，两次一致 |
| verify_week2.py（16 项） | 16/16 PASS |
| retrieval.py --self-test | 10/10 PASS |
| eval/path_check.py（原 20 条标注） | 20/20 PASS；hops 分布 4:8 / 3:8 / 0:4 与标注一致；4 条 E02 保持 |
| w3 边界 case（12 例） | 12/12 PASS（第 7/15 天含边界、第 8/16 天窗口外） |
| w4 七簇检查 cluster_check.py（24 项） | 24/24 PASS：7/7 完整链路；q_rule_1 14 有规则 + 4 E02；q_rule_2 7 规则 × 17 标准 = 17/17；q_rule_3 全展开；q_window/q_evidence 一致 |
| w4 七簇窗口边界 | 14/14 PASS（第 N 天 4 跳、第 N+1 天 3 跳） |
| eval/a2_acceptance_demo.py | 10/10 PASS |

**w3 归因结论**：A 侧图谱路径与跳数全部正确，图谱层失败 0 条（路径错误 0 / 多跳断裂 0）；真实缺陷在订单层——按 D 的 20 条标注对齐前，`tasks.json` 的 20 个订单号有 19 个不在 `orders.csv`，且 `t_006` 图上 1 天与题面 7 天冲突。将 `orders.csv` 以标注为准从 10 笔对齐为 20 笔后，`order_ready` 由 1/20 提升到 20/20、天数冲突 1→0，路径核验保持 20/20；这说明“图能查通”与“订单数据够用”是两件事。

**w4 七簇验证**：`R1–R7` 每条规则簇均具备完整 4 跳路径（商品→品类→规则→窗口→标准），5 条 Cypher 在 7 条规则 / 17 条标准上全部回归通过；既有 E02 样本 P007–P010 仍返回空路径 + E02。

![图 2　图谱完整性校验：86 节点 / 77 关系，16/16 PASS](../screenshots/w4_counts_terminal.png)

![图 3　七簇完整链路、查询回归与 7 簇边界：24/24 PASS](../screenshots/w4_cluster_check_terminal.png)

## 7　对照实验与局限

**纯向量基线（无图谱分支）**：把 `rules + windows + standards` 拼成规则文本块入 `char-ngram-tfidf` 向量库，与图谱分支同批 20 条任务、只换检索层。w3 7 个 chunk 时 hit@1 9/16、hit@5 12/16、MRR 0.6187；w4 追加 4 簇后 17 个 chunk，同批旧任务指标为 **hit@1 {bl['hit_at_1']}/16、hit@5 {bl['hit_at_5']}/16、MRR {bl['mrr']}**。向量基线只能给出规则文本块，拿不到“途经哪条规则、哪个窗口、哪个标准”的路径与 `rule_evidence`，因此无法据此裁决；这也是图谱分支不可被纯向量替代的原因。w3 的 7 chunk 数字保留在 `eval/before|after`，引用时必须写明 chunk 口径。

**局限**：① 种子为课程演示数据，不代表真实平台政策；② 标准按规则条款裁剪（R2 仅“无明显破损”1 条、全库 17 条），不是每条规则覆盖 5 类；③ `C_DIGITAL` / `C_FRESH` 仍无规则，4 条 E02 样本保留，若补规则会改变 E02 分布，属 1.x 数据变更；④ 契约超窗措辞（W3-03）待 D 在 v1.2 会签，C 侧按第 4 节优先级实现；⑤ E02 样本缺 `product_id` 只能品类级复核（W3-04）；⑥ w4 新增 8 条场景建议为 A 侧提案（NOT Gold），未写入任何已分配任务，后续由 D 复核决定是否并入正式评测集。

## 8　小结

图谱与数据工程模块把售后规则从代码中的 if-else 变成可查询、可比对、可追溯的路径：6 类节点 5 类关系固定了数据边界，四字段与 `rule_evidence` 固定了对外接口；w4 将规则场景从 3 簇扩充到 **7 簇完整正常链路**（86 节点 / 77 关系），并在现有库增量追加、结构与查询零改动的前提下通过 24/24 验证。图谱层在 w3 路径归因中失败 0 条，w4 原 20 条标注 20/20 无回归，能够为编排层提供可核验的推理链与证据，支撑端到端判决与失败归因。
"""
OUT_MD.parent.mkdir(parents=True, exist_ok=True)
OUT_MD.write_text(md, encoding="utf-8")

# ---------- Word ----------
doc = Document()
# page margins & base font
for section in doc.sections:
    section.top_margin = Inches(0.85); section.bottom_margin = Inches(0.85)
    section.left_margin = Inches(0.95); section.right_margin = Inches(0.95)
st = doc.styles["Normal"]
st.font.name = "宋体"; st.font.size = Pt(10.5)
st._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
st.paragraph_format.line_spacing = 1.35
st.paragraph_format.space_after = Pt(5)
for name, size in [("Heading 1", 15), ("Heading 2", 12), ("Heading 3", 11)]:
    h = doc.styles[name]
    h.font.name = "微软雅黑"; h.font.size = Pt(size); h.font.bold = True
    h._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    h.font.color.rgb = RGBColor(0x1F, 0x38, 0x64)


def para(text, bold=False, size=None, align=None, italic=False, space_after=5):
    p = doc.add_paragraph()
    r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align: p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    return p


def bullet(text):
    p = doc.add_paragraph(style="List Bullet")
    r = p.add_run(text); r.font.size = Pt(10.5)
    p.paragraph_format.space_after = Pt(3)
    return p


def table(headers, rows, widths=None, font_size=9):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]; cell.text = ""
        r = cell.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(font_size)
        shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), "D9E2F3")
        cell._tc.get_or_add_tcPr().append(shd)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(font_size)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def caption(text):
    p = para(text, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, space_after=8)
    p.runs[0].font.color.rgb = RGBColor(0x59, 0x59, 0x59)
    return p


# Title
para("图谱与数据工程模块（角色 A）", bold=True, size=20, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
para("《多模态电商售后 GraphRAG 智能体》整合报告模块稿", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
para("2026-12-23　|　w4 七簇口径：86 节点 / 77 关系　|　可直接并入整合报告第 3.1 节", size=9.5,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
para("口径说明：接口四字段、跳数、枚举、ID 与 5 条 Cypher 未变；本模块替代 v0.9 草稿中 A 侧旧数字（48/43、3 规则、7 标准）。",
     size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, space_after=12)

doc.add_heading("1　模块定位与不可替代性", level=1)
para("售后能否退换由“商品 → 品类 → 规则 → 时间窗口 / 破损标准”共同决定。若把这套规则写成 if-else，既无法解释判决依据，也无法在改政策时只改数据、不改代码，更无法把一次失败定位到“错在哪一跳”。图谱与数据工程（A）的职责，就是把规则、窗口与标准做成可查询、可比对、可追溯的路径载体，为编排层的 graph_retrieve 与 decide 提供结构化证据。")
para("缺了这一模块，规则与窗口没有数据载体，decide 只能硬编码业务结论，“依据可查”与“按跳归因”都不成立。A 侧只负责数据层：Neo4j Schema、种子数据、Cypher 路径查询、检索节点、完整性校验与容器内初始化；不写 B/C/D/E 业务代码，跨模块口径分歧只记录并反馈。")

doc.add_heading("2　图谱数据模型", level=1)
para("图谱保持 w1 定稿的 6 类节点、31 个属性、5 类关系、3 个唯一约束、2 个检索索引；w2–w4 只扩充或对齐数据，结构与关系方向未改。")
table(["节点", "关键属性", "约束 / 索引"], [
    ["Product", "product_id、name、category_id、brand、price、status", "唯一约束 product_id_unique；索引 product_name_idx"],
    ["Category", "category_id、name、level、parent_category_id", "唯一约束 category_id_unique"],
    ["Rule", "rule_id、rule_name、category_id、decision、priority、outside_window_decision", "唯一约束 rule_id_unique"],
    ["Window", "window_id、days、start_from、rule_id", "window_id = W_<rule_id>"],
    ["Standard", "standard_id、damage_type、is_non_human、threshold、rule_id", "standard_id = S_<rule_id>_<slug>；索引 standard_damage_type_idx"],
    ["Order", "order_id、product_id、signed_date、pay_time、buyer_id、status", "Order -[:RefersTo]-> Product 外键"],
], widths=[0.75, 3.05, 2.95], font_size=8.5)
table(["起点", "关系", "终点", "含义", "跳数"], [
    ["Product", "BelongsTo", "Category", "商品属于品类", "第 1 跳"],
    ["Category", "AppliesTo", "Rule", "品类适用规则", "第 2 跳"],
    ["Rule", "HasWindow", "Window", "规则包含时间窗口", "第 3 跳"],
    ["Rule", "HasStandard", "Standard", "规则包含破损标准", "第 4 跳（起点是 Rule）"],
    ["Order", "RefersTo", "Product", "订单指向商品", "不参与规则路径"],
], widths=[0.85, 0.95, 0.95, 1.55, 1.75], font_size=8.5)
bullet("冻结枚举：damage_type 只允许 裂痕 / 污渍 / 缺件 / 包装破损 / 无明显破损 5 值；decision 与 outside_window_decision 只允许 可退换 / 不可退换 / 需人工 3 值，逐字一致，不加空格。")
bullet("跳数口径：商品→品类→规则→窗口记 3 跳（窗口外或标准未覆盖）；继续取标准记 4 跳（窗口内且命中标准）；查不到规则返回 0 跳 + error=E02。不变量：节点数 = hops + 1、len(path_rels) = hops。")

doc.add_heading("3　种子数据与七簇场景扩充", level=1)
para("w4 在现有库上追加 4 个品类、8 个商品、4 条规则、4 个窗口、10 条标准与 8 笔订单，形成七簇完整链路；原有 P001–P010、R1–R3、20 笔标注订单与 4 条 E02 样本保持不变。")
para("当前规模：9 品类 / 18 商品 / 7 规则 / 7 窗口 / 17 标准 / 28 订单 → 86 节点 / 77 关系（结构 58 = 18+9+7+7+17；关系 49 = 18+7+7+17，另加 28 条订单关系）。历史口径：w1 33/28、w2 定稿 38/33、w3 48/43。", bold=True)
cl_rows = []
for c in cc["clusters"]:
    cl_rows.append([c["rule_id"], c["category_id"] + " " + c["category_name"],
                    "、".join(p["product_id"] for p in c["products"]), f"{c['window_days']} 天",
                    c["decision"], c["outside_window_decision"],
                    "、".join(s["damage_type"] for s in c["standards"]) + f"（{len(c['standards'])}）"])
table(["簇", "品类", "商品", "窗口", "Rule.decision（规则字段）", "窗外结论", "标准（damage_type）"], cl_rows,
      widths=[0.4, 1.25, 0.75, 0.55, 0.65, 0.65, 2.25], font_size=8)
bullet("R1–R3 沿用既有三簇（手机 / 家电 / 服饰）；R4–R7 为 w4 新增（美妆个护 / 家居日用 / 运动户外 / 宠物用品），新规则全部落在新品类上。")
bullet("表中 Rule.decision 与 outside_window_decision 是图谱规则字段，不是 decide 的最终判决；最终结论仍须由 C 按判定优先级、窗口天数、证据与人为因素执行。R4–R7 的规则字段值为 w4 提案口径，待组长 / D 确认（W4-01）；若需调整只改 rules.csv 对应一行并重灌。")
bullet("C_DIGITAL（P007/P008）与 C_FRESH（P009/P010）仍无规则，这是有意保留的 E02 对照（不参与 7 个规则簇）：原 20 条标注中的 4 条 E02 样本正依赖这两个无规则品类，若补规则会改变原标注的路径与 hops，需 D/组长会签。")
bullet("订单：前 20 笔与 eval/input/tasks.json 的 20 个订单号逐条一致（t_006 签收 7 天边界）；w4 追加 O20261221021–O20261228028 8 笔，覆盖 R4–R7 的窗口内、超窗与边界当天（R4 第 7 天、R5 第 15 天）。")
bullet("现有库追加：在 w3 的 48/43 库上不带 --reset 直接执行 init_graph.py，脚本以 MERGE 灌入新种子、不删旧节点，实测达到 86/77；--reset 连跑两次结果一致（幂等）。结构、约束、索引、5 条 Cypher 均未改。")
bullet("变更补登：docs/changelog.md 补齐 w2 曾发生的品类/商品重编号与 outside_window_decision 列新增（回应整合报告 v0.9 5.3 的记账问题），并记录 w4 1.3 变更。")
doc.add_picture(str(ROOT / "docs/screenshots/w4_graph_7clusters.png"), width=Inches(6.55))
doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
caption("图 1　七簇完整正常链路布局（真实 Neo4j 数据渲染，86 节点 / 77 关系；4×2 面板：R1–R7 + E02 对照）")

doc.add_heading("4　路径查询与对外接口", level=1)
para("A 侧向编排层提供 5 条 Cypher 模板与 1 个检索节点，对外只暴露契约固定的四字段。")
table(["文件", "用途", "参数", "跳数"], [
    ["q_rule_1.cypher", "商品→品类→规则→窗口（基线）", "$product_id", "3"],
    ["q_rule_2.cypher", "追加一个破损标准（窗口内命中）", "$product_id、$damage_type", "4"],
    ["q_rule_3.cypher", "窗口 + 全部标准（自适应）", "$product_id、$damage_type（可空）", "3 或 4"],
    ["q_window.cypher", "窗口天数 + outside_window_decision", "$rule_id", "辅助，不参与路径"],
    ["q_evidence.cypher", "rule_evidence 四子字段", "$rule_id、$damage_type", "辅助，不参与路径"],
], widths=[1.35, 2.45, 1.65, 1.3], font_size=8.5)
para("检索节点 graph/retrieval.py 提供 retrieve()（7 键，含 error）、retrieve_path()（6 键，供 C 的 validate_path）与 graph_retrieve(state)（契约 §4.3 的 state 入参出参）。字段口径如下：")
table(["字段", "类型", "说明"], [
    ["path_nodes", "array<string>", "元素 Type:id，按访问顺序；长度 = hops+1"],
    ["path_rels", "array<string>", "关系类型名，长度 = hops"],
    ["hops", "int", "3 / 4；查不到规则为 0 + E02"],
    ["rule_ids", "array<string>", "升序，R1–R7"],
    ["category_id", "string / null", "从路径回填"],
    ["rule_evidence", "object / null", "{standard_id, damage_type, is_non_human, threshold}；3 跳为 null"],
    ["error", "string / null", "商品不存在 / 品类无规则 / 缺窗口 → E02，四字段为空数组/0，不抛异常、不 500"],
], widths=[1.0, 1.25, 4.5], font_size=8.5)
para("判定优先级（与 C 的约定）：① error 非空 → 需人工；② signed_days > window.days → 取 Rule.outside_window_decision（图谱字段，禁止硬编码）；③ 窗口内且 rule_evidence 非空 → 按标准 / Rule.decision 判；④ 窗口内且证据为 null → 需人工。is_non_human 与 threshold 是规则属性/文字口径，不是本次实际成因；图谱层只负责给出可核验字段，不在数据层替 decide 下业务结论。")
para("真实输出示例（本机 Neo4j 5.26，w4 口径）：", bold=True)
bullet("retrieve('P001', ['裂痕'], signed_days=3) → 4 跳 Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_crack，rule_evidence.standard_id=S_R1_crack，error=null。")
bullet("retrieve('P011', ['包装破损'], signed_days=7)（w4 新增 R4 边界当天）→ 4 跳 Standard:S_R4_pkg，rule_ids=['R4']，error=null。")
bullet("retrieve('P011', ['包装破损'], signed_days=9) → 3 跳只到 Window:W_R4，rule_evidence=null，窗口外结论由 q_window 给出（不可退换）。")
bullet("retrieve('P007', ['裂痕'])（C_DIGITAL 无规则）→ path_nodes=[]、hops=0、error=E02。")

doc.add_heading("5　建图、增量追加与完整性校验", level=1)
para("graph/init_graph.py 实现“等库就绪 → 可选清库 → 建 schema → 灌 6 张 CSV → 完整性校验 → 生成报告”。所有写入使用 MERGE，支持 --reset、--verify-only、--wait 与 --log-dir；deploy/init_data.py 与 docker-entrypoint.sh 供容器 compose 在 Neo4j healthy 后自动初始化，口令只从 .env / 环境变量读取，日志与报告不打印口令。退出码统一为 0 成功 / 1 数据错误 / 2 连接失败。")
bullet("graph/seed/check_seed.py：静态 10 项校验（编码、表头、行数、主键、枚举、外键、规则覆盖、数值、订单日期与 pay_time 时区）。")
bullet("graph/verify_week2.py：库内 16 项校验（6 类节点计数、58+N / 49+N 合计、孤立节点 0、7 条规则窗口与标准覆盖 7/7、订单外键 0 悬空、pay_time 含时区、3 约束 2 索引、两次读一致）。")
bullet("增量追加证据：docs/w4/incremental_append.md（w3 48/43 → w4 86/77，未删除旧节点）；docs/graph_report.md 与 docs/verify_week2.json 均为脚本生成产物，不手改数字。")

doc.add_heading("6　实测结果与问题归因", level=1)
table(["验证项", "实测结果"], [
    ["check_seed.py（静态 10 项）", "10/10 PASS（9 品类 / 18 商品 / 7 规则 / 7 窗口 / 17 标准 / 28 订单）"],
    ["init_graph.py --reset（两次）", "86 节点 / 77 关系 / 孤立 0 / 订单 28 / 外键 0 / 缺时区 0，两次一致"],
    ["verify_week2.py（16 项）", "16/16 PASS"],
    ["retrieval.py --self-test", "10/10 PASS"],
    ["eval/path_check.py（原 20 条标注）", "20/20 PASS；hops 分布 4:8 / 3:8 / 0:4 与标注一致；4 条 E02 保持"],
    ["w3 边界 case（12 例）", "12/12 PASS（第 7/15 天含边界、第 8/16 天窗口外）"],
    ["w4 七簇检查 cluster_check.py（24 项）", "24/24 PASS：7/7 完整链路；q_rule_1 14 有规则 + 4 E02；q_rule_2 7 规则 × 17 标准 = 17/17；q_rule_3 全展开；q_window/q_evidence 一致"],
    ["w4 七簇窗口边界", "14/14 PASS（第 N 天 4 跳、第 N+1 天 3 跳）"],
    ["eval/a2_acceptance_demo.py", "10/10 PASS"],
], widths=[2.2, 4.55], font_size=8.5)
para("w3 归因结论：A 侧图谱路径与跳数全部正确，图谱层失败 0 条（路径错误 0 / 多跳断裂 0）；真实缺陷在订单层——按 D 的 20 条标注对齐前，tasks.json 的 20 个订单号有 19 个不在 orders.csv，且 t_006 图上 1 天与题面 7 天冲突。将 orders.csv 以标注为准从 10 笔对齐为 20 笔后，order_ready 由 1/20 提升到 20/20、天数冲突 1→0，路径核验保持 20/20；这说明“图能查通”与“订单数据够用”是两件事。")
para("w4 七簇验证：R1–R7 每条规则簇均具备完整 4 跳路径（商品→品类→规则→窗口→标准），5 条 Cypher 在 7 条规则 / 17 条标准上全部回归通过；既有 E02 样本 P007–P010 仍返回空路径 + E02。")
doc.add_picture(str(ROOT / "docs/screenshots/w4_counts_terminal.png"), width=Inches(5.9))
doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
caption("图 2　图谱完整性校验：86 节点 / 77 关系，16/16 PASS（真实执行抓取）")
doc.add_picture(str(ROOT / "docs/screenshots/w4_cluster_check_terminal.png"), width=Inches(6.35))
doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
caption("图 3　七簇完整链路、查询回归与 7 簇边界：24/24 PASS（真实执行抓取）")

doc.add_heading("7　对照实验与局限", level=1)
para(f"纯向量基线（无图谱分支）：把 rules + windows + standards 拼成规则文本块入 char-ngram-tfidf 向量库，与图谱分支同批 20 条任务、只换检索层。w3 7 个 chunk 时 hit@1 9/16、hit@5 12/16、MRR 0.6187；w4 追加 4 簇后 17 个 chunk，同批旧任务指标为 hit@1 {bl['hit_at_1']}/16、hit@5 {bl['hit_at_5']}/16、MRR {bl['mrr']}。向量基线只能给出规则文本块，拿不到“途经哪条规则、哪个窗口、哪个标准”的路径与 rule_evidence，因此无法据此裁决；这也是图谱分支不可被纯向量替代的原因。w3 的 7 chunk 数字保留在 eval/before|after，引用时必须写明 chunk 口径。")
para("局限：① 种子为课程演示数据，不代表真实平台政策；② 标准按规则条款裁剪（R2 仅“无明显破损”1 条、全库 17 条），不是每条规则覆盖 5 类；③ C_DIGITAL / C_FRESH 仍无规则，4 条 E02 样本保留，若补规则会改变 E02 分布，属 1.x 数据变更；④ 契约超窗措辞（W3-03）待 D 在 v1.2 会签，C 侧按第 4 节优先级实现；⑤ E02 样本缺 product_id 只能品类级复核（W3-04）；⑥ w4 新增 8 条场景建议为 A 侧提案（NOT Gold），未写入任何已分配任务，后续由 D 复核决定是否并入正式评测集。")

doc.add_heading("8　小结", level=1)
para("图谱与数据工程模块把售后规则从代码中的 if-else 变成可查询、可比对、可追溯的路径：6 类节点 5 类关系固定了数据边界，四字段与 rule_evidence 固定了对外接口；w4 将规则场景从 3 簇扩充到 7 簇完整正常链路（86 节点 / 77 关系），并在现有库增量追加、结构与查询零改动的前提下通过 24/24 验证。图谱层在 w3 路径归因中失败 0 条，w4 原 20 条标注 20/20 无回归，能够为编排层提供可核验的推理链与证据，支撑端到端判决与失败归因。")

doc.save(OUT_DOCX)
print("saved:", OUT_DOCX)
print("saved:", OUT_MD)
