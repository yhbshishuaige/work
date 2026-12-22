# 多模态电商售后 GraphRAG 智能体 · 图谱与数据工程（角色 A）

> **w4 口径（七簇场景扩充）**：在 w3 现有库上**追加** 4 品类 / 8 商品 / 4 规则 / 4 窗口 / 10 标准 / 8 订单，不改既有 P001–P010、R1–R3、20 笔标注订单与 4 条 E02 样本。当前规模 **86 节点 / 77 关系**（结构 58 + 订单 28；关系 49 + 28），**7 条规则簇 R1–R7 各成一条完整正常链路**（Product→Category→Rule→Window→Standard）。w3 的 48/43（7 标准 + 20 订单）为历史口径，w2 的 38/33、w1 的 33/28 亦保留为历史口径。
>
> **w4 验收一条命令**：`python3 eval/w4/cluster_check.py --out-dir eval/w4`（24/24 PASS）；七簇布局图 `docs/screenshots/w4_graph_7clusters.png`；新增场景建议 `eval/w4/w4_scenario_tasks_proposal.json`（8 条，供 B 补图、D 复核，不改 `eval/input/tasks.json`）。
>
> 仓库状态：**w1 + w2 + w3 + w4 A 侧交付完成**（w4 在 work4/pi 同步；实现与提交在 work1_pi）。B/C/E/D 的代码按周并入对应目录。
> 维护人：A（图谱与数据工程）　|　接口基准：《接口契约 v1.1/v1.2》（四字段/跳数/枚举/ID 未变）　|　最近更新：2026-12-22
> 交接提示：新接手的人从第 1、4、9 节开始读，遇到环境问题直接翻 `Q&A.md`；要跟其他成员对齐的口径在 `confirm_list.md` 与 `docs/w4/w4_confirm_list.md`；历史变更补登见 `docs/changelog.md`。

> **角色代号说明**（对应《分工说明总览表_调整版》）：**A** 图谱与数据工程 ｜ **B** 多模态感知 ｜ **C** 编排与工具层 ｜ **D** 评测与归因 ｜ **E** 部署与可观测性 ｜ **F** 集成与交付（D、F 为同一人）；**组长** 为分工表外的统筹角色。全文以代号指代成员。

## 1. 这个项目在做什么

电商售后里"能不能退换"是多条件组合判断：用户发来一张破损照片 + 一句话诉求，客服要同时核对**订单指向的商品 → 商品所属品类 → 该品类适用的售后规则 → 规则里的时间窗口与破损标准**。四个条件都成立才能给结论。

直接把政策文本丢给大模型有三个结构性缺口：检索单元是文本块而不是关系路径（条件是否"同时成立"无从约束）、图片标签游离在检索之外（不参与取哪条规则）、失败不可定位（只知道错，不知道是识别错、跳错边、还是跳数不足）。

本项目的做法是用 **Neo4j 存售后知识图谱**，让"商品→品类→规则→时间窗口/破损标准"成为一条可查询、可比对、可复现的路径；用 LangGraph 把链路拆成显式节点；用过程级指标（路径是否正确、跳数是否走全、模态条件是否进入查询、工具调用顺序）做失败归因。

三个研究问题：**P1** 知识怎么组织成可多跳遍历的图；**P2** 图片标签怎么变成检索过滤条件；**P3** 怎么让每条失败样本落到具体节点与具体跳。

分层：数据层（Neo4j + 订单 mock）→ 编排层（LangGraph 五节点）→ 服务层（FastAPI `/chat`）→ 可观测层（Prometheus/Grafana）。本仓库目前覆盖**数据层**（A 侧）的全部交付。

## 2. 仓库现状与目录

```
.
├── README.md                 本文件：项目说明 + 接手指南
├── Q&A.md                    环境/运行/接口/验收的高频问答（含演示口令与取舍）
├── confirm_list.md           需要与 B/C/D/E/组长确认的口径清单（v1.1 版）
├── .env                      Neo4j 连接配置（含本机演示口令，按团队约定入库）
├── .gitignore
├── requirements.txt          依赖汇总（锁定具体版本）
├── graph/                    ★ A 侧核心：图谱与数据工程
│   ├── schema.cypher         6 节点 / 5 关系 / 3 唯一约束 / 2 索引
│   ├── neo4j_schema.md       Schema 说明（31 属性、关系、跳数、枚举、契约对齐）
│   ├── init_graph.py         一键建图（--wait / --reset / --report / --log-dir）
│   ├── verify_week2.py       w2 16 项机器校验（计数/孤立/覆盖/外键/约束/幂等读）
│   ├── retrieval.py          w2 检索节点：四字段 + rule_evidence，E02 降级
│   ├── docker-entrypoint.sh  容器 entrypoint（等库→建 schema→灌数→校验→报告）
│   ├── requirements.txt
│   ├── seed/                 6 张表 + check_seed.py；orders.csv 为 w3 标注对齐 20 笔（orders_w2_backup.csv 为 w2 原表）
│   ├── queries/              q_rule_1..3 + q_window + q_evidence + query_notes.md
│   ├── baseline/             w2 纯向量基线（建索引/查询/批量跑/索引文件）
│   └── logs/                 运行日志（.gitignore 排除）
├── eval/                     路径核验、验收演示与 w3 证据（A 侧产出，D 侧任务副本只读）
│   ├── input/tasks.json      组长标注的只读副本（sha256 记录在 path_check.json）
│   ├── w4/                   w4 证据：cluster_check.py（七簇完整链路+查询回归+边界）、render_7clusters.py、scenario_catalog.py
│   ├── path_check.py|md|csv|json   20 条 gold_path 逐条核验
│   ├── a2_acceptance_demo.py  验收一键演示（10 项，w3 起 48/43 口径）
│   ├── vector_baseline_*.jsonl|json 基线批量结果（w4 当前 17 chunk：hit@1 7/16、hit@5 11/16、MRR 0.5177；w3 历史留档在 before/after）
│   ├── before/ after/        w3 修复前后同批实测证据（脚本生成，含控制台日志）
│   └── w3/                   w3 五个证据脚本：order_precheck / cypher_evidence / boundary_cases / build_orders_snapshot / error_stats
├── deploy/                   w2：容器初始化对接（给 E 合并用）
│   ├── docker-compose.a2.yml neo4j + init-data 最小示例
│   ├── init_data.py          容器内入口（转交 init_graph.py，退出码一致）
│   └── logs/                 容器内建图日志
├── docs/
│   ├── graph_report.md       建图报告（脚本生成，当前 86/77 口径）
│   ├── screenshots/          w1/w2/w3 验收截图（w3 四张 20261208，48/43 口径）
│   ├── week1_selfcheck_yanghaobo.md / selfcheck_yanghaobo.md   w1 / w2 自查表
│   ├── w3_selfcheck_yanghaobo.md     w3 自查表（含一键复跑清单）
│   ├── w3_confirm_list.md    w3 待确认清单（W3-01~09，带回复列）
│   ├── w3_response_to_d.md   对 D 待办 #9/#10/#11 的客观说明与解决方案
│   ├── w3/                   三态归因统计表（md|csv，表头含 task_id）+ 修复前后对比报告
│   ├── a_response_to_c.md    给 C 的字段/证据/窗口外口径问答
│   ├── a2_acceptance_demo.md 给组长的 10 分钟演示手册
│   ├── container_init.md / container_report.md   w2 容器初始化说明与报告（历史证据）
│   └── vector_baseline.md    纯向量基线的切片、字段、命中率与对照调用
├── tools/style_kit.py        周交付 xlsx 统一样式工具（XLSX_STYLE_GUIDE 第 12 节）
├── W3_README.md              w3 产物导航（四项要求 → 文件对照）
├── W4_README.md              w4 产物导航（七簇扩充 → 文件对照）
├── docs/changelog.md         版本与字段变更补登（含 outside_window_decision / 品类商品重编号）
├── w3杨昊博图谱与数据工程1.2.xlsx   w3 交付件（历史）
├── w4杨昊博图谱与数据工程1.3.xlsx   w4 交付件（七簇口径，十页定稿样式）
├── 第三周报告_w3杨昊博.docx        第三周要求 A 段证据版（历史）
└── 第四周报告_w4杨昊博.docx        第四周七簇扩充证据版
```

第 2 周起 B 的 `vision/`、C 的 `orchestrator/`、E 的 `api/`、D 的 `eval/` 会并入同级目录。

## 3. 图谱数据模型

**6 类节点**：`Product`、`Category`、`Rule`、`Window`、`Standard`、`Order`（共 31 个属性）。

**5 类关系**（方向固定）：

```
(:Product)-[:BelongsTo]->(:Category)   商品属于品类
(:Category)-[:AppliesTo]->(:Rule)      品类适用规则
(:Rule)-[:HasWindow]->(:Window)        规则包含时间窗口
(:Rule)-[:HasStandard]->(:Standard)    规则包含破损标准
(:Order)-[:RefersTo]->(:Product)       订单指向商品
```

**跳数口径**（与 `gold_hops`、`state.hops` 三处一致）：

| 路径 | hops | 节点数 | 何时返回 |
| --- | --- | --- | --- |
| 商品 → 品类 → 规则 → 时间窗口 | 3 | 4 | 窗口外；或破损类型未被该规则标准覆盖 |
| 商品 → 品类 → 规则 → 破损标准（不取窗口） | 3 | 4 | 契约保留形状，本项目不单独使用 |
| 商品 → 品类 → 规则 → 窗口 → 破损标准 | 4 | 5 | 窗口内且破损类型命中标准 |

**冻结枚举**（逐字一致，不加空格）：

- `Rule.decision` / `Rule.outside_window_decision` ∈ `可退换` / `不可退换` / `需人工`
- `Standard.damage_type` ∈ `裂痕` / `污渍` / `缺件` / `包装破损` / `无明显破损`

**当前数据规模（w4 七簇）**：9 品类 / 18 商品 / **7 套规则** / 7 个窗口 / **17 条标准** / **28 笔订单** → **86 节点 / 77 关系**（结构 58 = 18+9+7+7+17；关系 49 = 18+7+7+17，另加 28 笔订单关系）。前 20 笔订单号与 tasks.json 逐条一致；w4 追加 8 笔订单（O20261221021–O20261228028）覆盖 R4–R7 窗口内外与边界，既有 4 条 E02 样本（P007–P010）保持不变。

| 品类 | 商品 | 规则 | 标准 |
| --- | --- | --- | --- |
| `C_MOBILE` 手机数码 | P001、P002 | R1 可退换，7 天 | 裂痕、缺件、包装破损、污渍 |
| `C_APPLIANCE` 家用电器 | P003 空调、P004 洗衣机 | R2 需人工，15 天 | 无明显破损（其余类型交人工检测） |
| `C_APPAREL` 服饰鞋包 | P005 卫衣、P006 夹克 | R3 不可退换，7 天 | 污渍、缺件 |
| `C_DIGITAL` 电脑办公 | P007、P008 | 无规则 | —（E02 样本，保留） |
| `C_FRESH` 生鲜果蔬 | P009、P010 | 无规则 | —（E02 样本，保留） |
| `C_BEAUTY` 美妆个护（w4 新增） | P011 精华液、P012 口红 | R4 可退换，7 天 | 裂痕、缺件、包装破损 |
| `C_HOME` 家居日用（w4 新增） | P013 保温杯、P014 冷水壶 | R5 不可退换，15 天 | 裂痕、包装破损 |
| `C_SPORTS` 运动户外（w4 新增） | P015 跑鞋、P016 冲锋衣 | R6 可退换，15 天 | 裂痕、缺件、包装破损 |
| `C_PET` 宠物用品（w4 新增） | P017 喂食器、P018 航空箱 | R7 需人工，7 天 | 包装破损、无明显破损 |

主键生成规则：`Window.window_id = W_<rule_id>`；`Standard.standard_id = S_<rule_id>_<slug>`，slug 为 `裂痕→crack / 污渍→stain / 缺件→missing / 包装破损→pkg / 无明显破损→none`（`pkg` 与 D2-1 标注的 `S_R1_pkg` 对齐）。标准按规则实际条款裁剪，**不强制每条规则覆盖 5 类**——R2 只有"无明显破损"，其余类型走人工检测，这是设计而非缺漏。

## 4. 五分钟跑通

前置：Docker（`neo4j:5.26-community`）+ Python 3.11。

```bash
# 1) 起 Neo4j（口令就是 .env 里那个）
docker run -d --name neo4j-zmt -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/bnasdkjfghaskljfhtywasl neo4j:5.26-community

# 2) 装依赖
python -m pip install -r requirements.txt

# 3) 校验种子（不连库）
python graph/seed/check_seed.py        # 10 项 PASS，退出码 0

# 4) 建图
python graph/init_graph.py --reset     # 86 节点 / 77 关系，孤立节点 0，规则覆盖 7/7

# 5) 机器校验 + 检索自测
python graph/verify_week2.py           # 16/16 PASS
python graph/retrieval.py --self-test  # 10/10 PASS

# 6) 浏览器验证
#    http://localhost:7474  账号 neo4j，口令见 .env
CALL db.schema.visualization()         # 应画出 6 节点 5 关系
```

跑一条查询与一次检索：

```cypher
:param product_id => 'P001'
// 粘贴 graph/queries/q_rule_1.cypher 全文 → hops=3、rule_ids=['R1']
```

```bash
python graph/retrieval.py --product-id P001 --damage-types 裂痕 --signed-days 3
# → hops=4，rule_evidence.standard_id=S_R1_crack
python eval/path_check.py               # 20 条 gold_path 核验：20/20 通过
python eval/w3/order_precheck.py --out /tmp/chk.json   # w3 订单预检：order_ready 20/20
python eval/w3/boundary_cases.py --out /tmp/b.md       # w3 窗口边界：12/12 PASS（w4 回归仍 12/12）
python3 eval/w4/cluster_check.py --out-dir eval/w4     # w4 七簇完整链路 + 查询回归 + 7 簇边界：24/24 PASS
python3 eval/w4/render_7clusters.py                    # 渲染 7 簇布局图 docs/screenshots/w4_graph_7clusters.png
```

## 5. 常用命令

| 场景 | 命令 |
| --- | --- |
| 静态校验种子 | `python graph/seed/check_seed.py [--verbose]` |
| 全量重建（幂等） | `python graph/init_graph.py --reset` |
| 增量刷新 | `python graph/init_graph.py` |
| 只校验不灌数 | `python graph/init_graph.py --verify-only` |
| 等库就绪再灌（容器用） | `python graph/init_graph.py --wait 180 --reset` |
| 日志换目录 | `python graph/init_graph.py --reset --log-dir deploy/logs` |
| 16 项机器校验 | `python graph/verify_week2.py [--json docs/verify_week2.json]` |
| 检索节点自测 | `python graph/retrieval.py --self-test` |
| 单次检索 | `python graph/retrieval.py --product-id P001 --damage-types 裂痕,缺件 --signed-days 3` |
| 路径核验 | `python eval/path_check.py` |
| 建向量索引 | `python graph/baseline/build_index.py` |
| 基线批量跑 20 条 | `python graph/baseline/run_tasks.py` |
| 基线单条查询 | `python graph/baseline/query.py --query "手机屏幕裂了能退吗" --top-k 5` |
| 验收一键演示 | `python eval/a2_acceptance_demo.py` |
| w3 订单预检 | `python eval/w3/order_precheck.py --out eval/after/order_precheck.json` |
| w3 Cypher 证据 | `python eval/w3/cypher_evidence.py --out-dir eval/after` |
| w3 边界实测 | `python eval/w3/boundary_cases.py --out eval/after/boundary_cases.md` |
| w3 订单快照生成 | `python eval/w3/build_orders_snapshot.py [--dry-run]` |
| w3 统计与对比 | `python eval/w3/error_stats.py` → `docs/w3/` 三个文件 |
| w4 七簇完整链路/回归 | `python3 eval/w4/cluster_check.py --out-dir eval/w4`（24/24） |
| w4 七簇布局图 | `python3 eval/w4/render_7clusters.py` → `docs/screenshots/w4_graph_7clusters.png` |
| w4 新增场景建议 | `python3 eval/w4/scenario_catalog.py` → `eval/w4/w4_scenario_tasks_proposal.json`（8 条） |

退出码统一：`0` 成功 / `1` 数据错误（csv 缺列、外键悬空、枚举写错、规则缺窗口或标准）/ `2` 连接失败（口令错、容器没起、驱动没装）。所有脚本支持 `--help`。

## 6. 对外接口

### 6.1 图谱检索（A → C）

```python
from graph.retrieval import retrieve, retrieve_path, graph_retrieve

retrieve(product_id="P001", damage_types=["裂痕"], signed_days=3, category_id="C_MOBILE")
# → path_nodes / path_rels / hops / rule_ids / category_id / rule_evidence / error  共 7 键
retrieve_path(...)       # 同上但去掉 error，正好是 C 的 validate_path 接受的 6 键
graph_retrieve(state)    # 契约 §4.3：state 入参出参，只写自己字段
```

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `path_nodes` | `array<string>` | `Type:id`，如 `["Product:P001","Category:C_MOBILE","Rule:R1","Window:W_R1"]` |
| `path_rels` | `array<string>` | 关系类型名，长度 = `len(path_nodes) - 1` = `hops` |
| `hops` | `int` | 只 3/4；`节点数 = hops + 1` |
| `rule_ids` | `array<string>` | 升序 |
| `category_id` | `string \| null` | 从路径回填 |
| `rule_evidence` | `object \| null` | v1.1 §8.1：`standard_id / damage_type / is_non_human / threshold`；为 `null` 时 `decide` 必须转 `需人工` |
| `error` | `string \| null` | 查不到规则 → `E02`，四字段 `[]`/`0`，不抛异常、不 500 |

`signed_days` 影响跳数：窗口外只回 3 跳窗口路径（不取标准）；窗口内命中标准回 4 跳。

### 6.2 窗口外结论（A → C）

`Rule` 上新增 `outside_window_decision`（第 2 周按 D2-1 口径统一为 **`不可退换`**，与 t_004 / t_015 标注一致），`q_window.cypher` 会一并返回。C 的 `decide` 在 `signed_days > window.days` 时直接取该值，**不要在代码里硬编码业务结论**。

**判定优先级（C 侧实现时必须按这个顺序）**：
1. `signed_days > window.days` → 取 `outside_window_decision`（当前 `不可退换`）；
2. 窗口内且 `rule_evidence` 非空 → 按标准判；
3. 窗口内且 `rule_evidence = null`（破损类型未被标准覆盖）→ `需人工`。
注意：`rule_evidence=null` 在"窗口外"和"标准未覆盖"两种情况下都会出现，不能一律当"需人工"。

### 6.3 纯向量基线（A → D，第 3 周对照组）

`graph/baseline/`：一条标准一个规则文本块（`chunk_id / rule_id / text / damage_type`），`char-ngram-tfidf` 向量化（无需 GPU/模型下载），`top-k = 5` 返回 `chunks + score`。w4 扩到 17 个 chunk（R1 4 / R2 1 / R3 2 / R4 3 / R5 2 / R6 3 / R7 2）；同一批 20 条任务指标为 `hit@1 7/16`、`hit@5 11/16`、`MRR 0.5177`（只统计有规则的 16 条；w3 的 7 chunk 口径 `9/16、12/16、0.6187` 保留在 `eval/before|after`）。调用与限制见 `docs/vector_baseline.md`。

## 7. 验收对照

### 7.1 第 1 周（A-1～A-4、X-1）

| 编号 | 交付物 | 位置 | 现场怎么验 |
| --- | --- | --- | --- |
| A-1 | 图谱 Schema | `graph/schema.cypher`、`graph/neo4j_schema.md` | 空库执行零报错；`db.schema.visualization()` 出 6 节点 5 关系；抽 5 个属性与 `keys(n)` 对表 |
| A-2 | 种子数据 | `graph/seed/*.csv`、`check_seed.py` | `check_seed.py` 看 PASS；抽 2 条规则走"商品→品类→规则→窗口" |
| A-3 | 三条查询 | `graph/queries/q_rule_1..3.cypher`、`query_notes.md` | 各跑一次核 4 个字段与 hops；P999 看 0 行 |
| A-4 | 一键建图 + 报告 | `graph/init_graph.py`、`docs/graph_report.md` | `--reset` 计时；报告数字与 `MATCH` 计数一致 |
| X-1 | 仓库规范 | 本文件、`Q&A.md`、`.gitignore`、`requirements.txt` | 自查表四段；`git log` 有 ≥3 次带 `[A]` 的提交 |

> 第 1 周的数字（33 节点 / 28 关系、9 条标准、3 笔订单）已被第 2 周按 D2-1 对齐后的口径替代（38/33、7 条标准、10 笔订单）；w1 报告与截图保留作为当周汇报证据，不作为当前数据口径。

### 7.2 第 2 周（A2-1～A2-6、X2-1）

| 编号 | 交付物 | 位置 | 实测 |
| --- | --- | --- | --- |
| A2-1 | 检索节点（路径化返回） | `graph/retrieval.py`、`q_window`/`q_evidence`、`query_notes.md` | 自测 10/10；P999→E02；两次一致；多标签取最严重 |
| A2-2 | 订单扩到 10 笔 | `graph/seed/orders.csv`、`check_seed.py` | 10 项 PASS；R1/R2/R3 窗口内外 + 7/15 天边界全覆盖 |
| A2-3 | 完整性校验与报告 | `graph/verify_week2.py`、`docs/graph_report.md` | 16/16 PASS；38 节点/33 关系；孤立 0；覆盖 3/3 |
| A2-4 | 纯向量基线 | `graph/baseline/`、`docs/vector_baseline.md` | 7 chunk；top-5 每条带 rule_id；20 条同批跑通 |
| A2-5 | 容器内初始化 | `graph/init_graph.py`、`deploy/`、`docs/container_init.md` | compose up 自动灌数；两次 `--reset` 幂等；口令只读环境变量 |
| A2-6 | 标注路径核验 | `eval/path_check.py|md|csv|json` | **20/20 通过**（按 D2-1 对齐 seed 后） |
| X2-1 | 环境与自检 | `requirements.txt`、`docs/selfcheck_yanghaobo.md` | 依赖锁定 `neo4j==5.28.8`、`python-dotenv==1.2.4` |

### 7.3 第 3 周（第三周要求 A 侧四项 + 修复）

| 编号 | 交付物 | 位置 | 实测 |
| --- | --- | --- | --- |
| W3-① | 失败样本 Cypher 执行结果（匹配/不匹配） | `eval/before|after/cypher_evidence.md|json` | 逐边 MATCH 56/56；订单层 1/20→20/20；历史断点重放 + 对照组 |
| W3-② | 无图谱分支运行输出 | `eval/before|after/vector_baseline_*` | hit@1 9/16、hit@5 12/16、MRR 0.6187（修复前后一致） |
| W3-③ | 图谱错误统计表 | `docs/w3/graph_error_stats.md|csv` | 三态：匹配 20 / 路径错误 0 / 多跳断裂 0；表头含 task_id |
| W3-④ | 边界 case 与修复后复测 | `eval/*/boundary_cases.*`、`docs/w3/fix_comparison.md` | 边界 12/12；order_ready 1/20→20/20、天数冲突 1→0 |
| W3-修 | 订单快照以标注为准（10→20 笔） | `graph/seed/orders.csv`、`eval/w3/build_orders_snapshot.py` | check_seed 10/10；48/43；全套回归无回归 |

> w2 表中的 38/33 为当周历史口径；w3 起以 48/43 验收。C/E 重跑正式链路前须 `git pull` + `init_graph.py --reset`（W3-02）。

### 7.4 跨成员一致性 4 项

枚举 5 值（`standards.csv` 逐字）、state 四字段（`query_notes.md`）、跳数 3/4（契约 §3.1）、返回结构（固定四字段）——A 侧均已对齐，待 C/D 会签。

### 7.5 第 4 周（七簇场景扩充 + 证据）

> 对照《12.21-12.22 分工》A 侧：**扩充判定场景（商品规则）**；**最终图表布局要有正常完整链路 7 簇**；**图谱在现有库追加，结构和之前保持一致，保证查询语句正常跑**；并补登报告指出的版本/字段变更记录。

| 编号 | 交付物 | 位置 | 通过条件 | 实测 | 现场命令 |
| --- | --- | --- | --- | --- | --- |
| W4-1 | 七簇场景扩充（品类/商品/规则/窗口/标准/订单） | `graph/seed/*.csv` | 在现有库追加；既有 P001–P010 / R1–R3 / 20 订单 / 4 E02 不变 | 86 节点 / 77 关系；9 品类 / 18 商品 / 7 规则 / 7 窗口 / 17 标准 / 28 订单 | `python3 graph/init_graph.py --reset` |
| W4-2 | 七簇完整链路与查询回归 | `eval/w4/cluster_check.py|md|json` | 7 簇每条含 商品→品类→规则→窗口→标准；5 条 Cypher 全部可跑；原 20 条路径与 4 条 E02 无回归 | **24/24 PASS**；7/7 完整链路；17/17 标准覆盖组合 4 跳；7 簇边界 14/14；E02 4/4 保持 | `python3 eval/w4/cluster_check.py --out-dir eval/w4` |
| W4-3 | 最终七簇图谱布局 | `docs/screenshots/w4_graph_7clusters.png`、`docs/w4/graph_7clusters.json` | 图表呈现 7 条正常完整链路，数据来自真实 Neo4j | 4×2 面板：R1–R7 七簇完整链路 + E02 对照，标注 86/77 | `python3 eval/w4/render_7clusters.py` |
| W4-4 | 新增场景建议（给 B/D） | `eval/w4/w4_scenario_tasks_proposal.json`、`docs/w4/scenario_catalog.md` | 8 条（2 条/新增簇）字段对齐 tasks.json，含补图说明；不改 D 任务 | 8 条：5 条窗口内（4/3/4/3/4 跳）+ 3 条超窗边界外（3 跳）；全量实跑自图谱字段 | `python3 eval/w4/scenario_catalog.py` |
| W4-5 | 原功能全量回归 | `eval/w4/path_check.*`、`docs/verify_week2.json`、`eval/w4/` | w3 全套在新口径全绿 | check_seed 10/10；verify 16/16；检索自测 10/10；path_check 20/20；边界 12/12；a2 demo 10/10；incremental 追加验证通过 | 见 `docs/w4/w4_selfcheck_yanghaobo.md` §5 |
| W4-6 | 变更记录补登（回复报告整改 #6） | `docs/changelog.md` | 补登品类/商品重编号、outside_window_decision 列、w4 七簇变更 | 1.0→1.3 全量记录，含字段级影响 | 查 `docs/changelog.md` |
| W4-7 | 三张 w4 截图 + 交付件 | `docs/screenshots/w4_*.png`、`w4杨昊博图谱与数据工程1.3.xlsx`、`第四周报告_w4杨昊博.docx` | 带命令/标题/口径，嵌入交付件 | 七簇图 1 张 + 终端证据 2 张 | 查 07 页 |
| W4-8 | 文档与待确认同步 | `W4_README.md`、`docs/w4/w4_confirm_list.md`、`docs/w4/w4_selfcheck_yanghaobo.md`、`README.md`、`Q&A.md` | 口径、数字、命令与实测一致 | 4 段自查表 + 8 项待确认（W4-01–08） | — |

---

## 8. 已知限制与口径

1. 图谱是自制演示数据，不代表真实平台售后政策；接真实业务要换规则口径并重标评测集。
2. `orders.csv` 不在 w1 验收清单规定的 5 张表内，是可选演示数据；不提供时 `Order` 节点为空。
3. **标准按规则实际条款裁剪**：R2 只有"无明显破损"，因此家电的裂痕/包装破损/缺件/污渍都返回 3 跳 + `rule_evidence=null`，由 `decide` 转"需人工"。这是 D2-1 标注的口径，不是缺漏。
4. 窗口外结论统一为 `不可退换`（`Rule.outside_window_decision`），与 D2-1 的 t_004 / t_015 标注一致；C 取字段值，不硬编码。
5. `C_DIGITAL`、`C_FRESH` 无规则，P007–P010 是 E02 样本；20 条标注里 E02 共 4 条。
6. 仓库里的 `.env` 带本机演示口令（团队约定入库）；不是生产凭据，公开仓库能直接看到，验收若按"仓库无密钥"字面检查会命中，答复口径见 `Q&A.md`。
7. 截图是"当周汇报"用的证据：20261128 属 w1（33/28）、20261206 属 w2（40/35）、w3 四张 20261208 为 48/43 口径、w4 三张 20261222 为当前 86/77 口径；历史截图保留不改。
8. 基线使用 `char-ngram-tfidf` 而非嵌入模型：为了第 3 周"只切换检索层"的对照实验公平（无 GPU、无模型额度依赖）；指标偏低是数据规模小 + 规则条款裁剪所致；w4 扩到 17 chunk 后为 hit@1 7/16、hit@5 11/16、MRR 0.5177，是场景扩充的预期稀释，不是实现错误。
9. 超窗裁决口径 C v1.4 与 E 1.1 实现相反（窗口外→需人工 vs 取 `outside_window_decision`），待 D 契约 v1.2 会签（W3-03）；A 侧字段与 3 跳实现已就位，t_004/t_015 在会签前正式评测存在判错风险。
10. E02 样本（t_017~t_020）标注缺 `product_id`，订单快照按品类内商品保守映射（P007/P008/P010/P009，W3-04）；t_002/t_005 题面未写天数按窗口内缺省 3 天（W3-05）——均待 D 复核，不影响 E02 结论与 gold_hops。
11. w4 新增 R4–R7 走**新品类**（C_BEAUTY / C_HOME / C_SPORTS / C_PET），没有给 C_DIGITAL / C_FRESH 补规则，因此既有 4 条 E02 样本与 20 条 gold_path 不受影响；若后续要补这两类规则会改变 E02 分布，属 1.x 数据变更（W4-07）。
12. w4 后纯向量基线由 7 chunk 扩到 17 chunk，同批 20 条指标降为 hit@1 7/16、hit@5 11/16、MRR 0.5177；这是规则场景扩充后的预期稀释，w3 历史数字保留在 `eval/before|after`，引用时必须写明口径（W4-05）。

## 9. 给接手的人

**第一天做什么**：按第 4 节跑通 → 打开 `docs/selfcheck_yanghaobo.md` 看哪些没做 → 翻 `confirm_list.md` 看哪些口径悬着 → 再动代码。

**读文件顺序**：

1. 本文第 1、3、6 节 —— 项目在解决什么、图长什么样、对外给什么；
2. `graph/neo4j_schema.md` —— 31 个属性、关系方向、跳数、枚举、契约对齐；
3. `graph/queries/query_notes.md` —— 四字段、真实输出、空结果语义、`rule_evidence`、与 w1 的差异；
4. `docs/graph_report.md` —— 当前库里的真实数字与订单窗口覆盖；
5. `Q&A.md` —— 遇到的坑基本都在里面。

**常见故障**：

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `AuthError` | 容器口令与 `.env` 不一致 | 用 `Q&A.md` 的 `ALTER USER` 命令把容器口令改成 `.env` 里的值 |
| `ServiceUnavailable` | 容器没起好 | `docker ps`；Neo4j 首次启动需 20～40 秒；容器内用 `bolt://neo4j:7687`，本机用 `localhost` |
| `NEO4J_PASSWORD 未配置` | `.env` 丢了 | `git checkout HEAD -- .env` |
| check_seed 第 3 项 FAIL | rules.csv 少了 `outside_window_decision` 列 | 按 `graph/seed/rules.csv` 的 6 列重建 |
| check_seed 第 6 项 FAIL | 枚举写成"破损""裂痕破损"等 | 只 5 个冻结值 |
| 查询 0 行但不是坏事 | 该品类无规则（P007–P010） | 属 E02，正常 |
| 路径核验不通过 | 商品/品类/标准 ID 与 seed 不一致 | 跑 `python eval/path_check.py` 看断点 |
| 报告数字与 Browser 不一致 | 用的是旧报告 | `python graph/init_graph.py --reset` 重新生成 |
| 空库跑 demo，第①段 3 条查询 FAIL | 空库没数据（demo 灌数段在后面） | 现已自动：`a2_acceptance_demo.py` 会先检测空库并灌数；手动则先跑 `init_graph.py --reset` |

**不要做的事**：不要手改 `docs/graph_report.md` 与 `eval/path_check.md` 的数字（重跑会覆盖）；不要给 `Standard` 加第 6 种 `damage_type`；不要在 C 的 `decide` 里硬编码业务结论（窗口外取 `outside_window_decision`）；不要把 `.env` 的口令换成真实凭据。

## 10. 变更记录

| 日期 | 版本 | 变更 | 影响 |
| --- | --- | --- | --- |
| 2026-11-28 | 1.0 | w1：Schema、种子数据、三条查询、一键建图与报告 | 建立路径化检索 |
| 2026-11-29 | 1.0.1 | 按契约 v1.0 把 `path_nodes` 改为 `array<string>` | C/D 需按字符串解析 |
| 2026-12-06 | 1.1 | w2：检索节点 + `rule_evidence`、订单 3→10、7 条标准、基线库、容器初始化、路径核验 | **新增可选字段与脚本，四字段不变**，C/D 不需改代码 |
| 2026-12-06 | 1.1.1 | 按 D2-1 标注对齐 seed（`C_APPAREL`、P003/4 家电、P005/6 服饰、`S_*_pkg`、R2 仅 1 条标准）；新增 `outside_window_decision`；路径核验 11/20 → 20/20 | 结构节点 28；`decide` 取窗口外结论；标注口径需两人会签 |
| 2026-12-09 | 1.2 | w3：订单快照以标注为准（10→20 笔，t_006=7 天）；期望值 38/33→48/43；对照实验 / 三态归因 / 边界 12 例 / 修复前后复测全套证据（eval/before|after、docs/w3）；w3 截图 4 张；交付 xlsx 与第三周报告 docx | **数据变更，四字段/跳数/枚举/ID 不变**，C/D/E 代码零改动；拉新 seed 后 `init_graph --reset` 即同口径 |
| 2026-12-13 | 1.2（文档） | README 全面更新到 w3 口径；修正 W3_README 提交状态残留表述；新增 docs/w3_response_to_d.md（对 D 待办 #9/#10/#11 的说明） | 仅文档，无代码与数据变更 |
| 2026-12-22 | 1.3 | w4：现有库追加 4 簇（C_BEAUTY/C_HOME/C_SPORTS/C_PET，P011–P018，R4–R7，4 窗口，10 标准，8 订单）→ 86/77；新增七簇完整链路/查询回归/边界脚本、七簇布局图、8 条新增场景建议；补登 `docs/changelog.md`（品类商品重编号、outside_window_decision 列变更记录） | **数据变更 + 新增验证脚本，四字段/跳数/枚举/ID/5 条 Cypher 不变**；C/D/E 代码零改动，拉新 seed 后 `init_graph --reset` 即可 |

版本号规则（团队约定）：`2.0` 下游要改代码 / `1.x` 加功能或数据变更（接口不变）/ `1.0.1` 修 bug。w3 的 1.2 属数据变更升次版本位。
