# 多模态电商售后 GraphRAG 智能体 · 图谱与数据工程（角色 A）

> 仓库状态：**第 1 周（角色 A）交付完成**，A-1～A-4 与 X-1 全部落地并本机实测通过；B/C/E/D 的代码在第 2 周并入本仓库。
> 维护人：A（图谱与数据工程）　|　最近更新：2026-11-28　|　接口基准：《接口契约 v1.0》（D，2026-11-29 冻结）
> 交接提示：新接手的人从本文第 1、4、9 节开始读，遇到环境问题直接翻 `Q&A.md`；需要跟其他成员对齐的口径在 `confirm_list.md`。
> **角色代号说明**（对应《分工说明总览表_调整版》）：**A** 图谱与数据工程 ｜ **B** 多模态感知 ｜ **C** 编排与工具层 ｜ **D** 评测与归因 ｜ **E** 部署与可观测性 ｜ **F** 集成与交付（D、F 为同一人）；**组长** 为分工表外的统筹角色。全文以代号指代成员。

## 1. 这个项目在做什么

电商售后里"能不能退换"是一个多条件组合判断：用户发来一张破损照片 + 一句话诉求，客服要同时核对**订单指向的商品 → 商品所属品类 → 该品类适用的售后规则 → 规则里的时间窗口与破损标准**。四个条件都成立才能给结论。

直接把政策文本丢给大模型有三个结构性缺口：检索单元是文本块而不是关系路径（条件是否"同时成立"无从约束）、图片标签游离在检索之外（不参与取哪条规则）、失败不可定位（只知道错，不知道是识别错、跳错边、还是跳数不足）。

本项目的做法是用 **Neo4j 存售后知识图谱**，让"商品→品类→规则→时间窗口/破损标准"成为一条可查询、可比对、可复现的路径；用 LangGraph 把链路拆成显式节点；用过程级指标（路径是否正确、跳数是否走全、模态条件是否进入查询、工具调用顺序）做失败归因。

三个研究问题：**P1** 知识怎么组织成可多跳遍历的图；**P2** 图片标签怎么变成检索过滤条件而不是生成阶段的补充；**P3** 怎么让每条失败样本落到具体节点与具体跳。

## 2. 仓库现状与目录

```
.
├── README.md                 本文件：项目说明 + 接手指引
├── Q&A.md                    环境、命令、设计、验收的高频问答（含演示口令）
├── confirm_list.md           需要与其他 4 位成员确认的口径清单（发给他人用）
├── .env                      Neo4j 连接配置（含本机演示口令，按约定入库）
├── .gitignore
├── requirements.txt          依赖汇总（Python 3.11，锁大版本）
├── graph/                    ★ 角色 A 的交付：图谱与数据工程
│   ├── schema.cypher         A-1 6 节点 / 5 关系 / 3 唯一约束 / 2 索引
│   ├── neo4j_schema.md       A-1 Schema 说明（29 个属性、关系方向、跳数口径）
│   ├── init_graph.py         A-4 一键建图 + 完整性校验 + 生成报告
│   ├── requirements.txt
│   ├── seed/                 A-2 种子数据
│   │   ├── categories.csv    5 行
│   │   ├── products.csv      10 行
│   │   ├── rules.csv         3 行
│   │   ├── windows.csv       3 行
│   │   ├── standards.csv     9 行
│   │   ├── orders.csv        3 行（可选演示数据，撑起 Order 节点）
│   │   └── check_seed.py     10 项静态校验，PASS / FAIL + 退出码
│   ├── queries/              A-3 Cypher 路径模板
│   │   ├── q_rule_1.cypher   窗口路径（3 跳）
│   │   ├── q_rule_2.cypher   标准路径（4 跳）
│   │   ├── q_rule_3.cypher   完整证据链（3/4 跳自适应）
│   │   └── query_notes.md    返回契约、真实输出、实测记录、v1.1 提案
│   └── logs/                 运行日志（.gitignore 排除）
└── docs/
    ├── graph_report.md       完整性报告（脚本生成，含 3 张截图索引）
    ├── week1_selfcheck_yanghaobo.md  第 1 周自查表（四段）
    └── screenshots/          验收截图 3 张（可视化 / 计数 / 运行日志）
```

第 2 周起，B 的 `vision/`、C 的 `orchestrator/`、E 的 `deploy/`、D 的 `eval/` 会并入同级目录，结构见验收清单第 4 条。

## 3. 图谱数据模型

**6 类节点**：`Product`（商品）、`Category`（品类）、`Rule`（售后规则）、`Window`（时间窗口）、`Standard`（破损标准）、`Order`（订单）。

**5 类关系**（方向固定）：

```
(:Product)-[:BelongsTo]->(:Category)   商品属于品类
(:Category)-[:AppliesTo]->(:Rule)      品类适用规则
(:Rule)-[:HasWindow]->(:Window)        规则包含时间窗口
(:Rule)-[:HasStandard]->(:Standard)    规则包含破损标准
(:Order)-[:RefersTo]->(:Product)       订单指向商品
```

**跳数口径**（与评测集 `gold_hops`、state `hops` 三处一致）：

| 路径 | hops | 节点数 |
| --- | --- | --- |
| 商品 → 品类 → 规则 → 时间窗口 | 3 | 4 |
| 商品 → 品类 → 规则 → 破损标准（不取窗口） | 3 | 4 |
| 商品 → 品类 → 规则 → 窗口 → 破损标准 | 4 | 5 |

**冻结枚举**（大小写、写法逐字一致，不加空格）：

- `Rule.decision` ∈ `可退换` / `不可退换` / `需人工`
- `Standard.damage_type` ∈ `裂痕` / `污渍` / `缺件` / `包装破损` / `无明显破损`

**种子数据规模**：5 品类 / 10 商品 / 3 套规则 / 3 个窗口 / 9 条标准 / 3 笔演示订单。规则覆盖：R1 手机（可退换，7 天）、R2 家电（需人工，15 天）、R3 服饰（不可退换，7 天）；`C_DIGITAL`、`C_FRESH` 故意无规则，用来复现错误码 **E02「无匹配规则」**。

主键生成规则：`Window.window_id = W_<rule_id>`、`Standard.standard_id = S_<rule_id>_<damage_slug>`（crack/stain/missing/package/none），csv 里不写这两列——因为验收清单规定的 csv 列就 3/4 列，主键由 `init_graph.py` 生成。

## 4. 五分钟跑通

前置：Docker（`neo4j:5.26-community` 镜像，约 600 MB）+ Python 3.11。

```bash
# 1) 起 Neo4j（口令就是 .env 里那个）
docker run -d --name neo4j-zmt -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/bnasdkjfghaskljfhtywasl neo4j:5.26-community

# 2) 装依赖
python -m pip install -r requirements.txt

# 3) 校验种子数据（不连库，10 项检查）
python graph/seed/check_seed.py
# 期望：汇总：10 项通过，0 项失败 → PASS，退出码 0

# 4) 建图（清库→建 schema→灌数→校验→出报告）
python graph/init_graph.py --reset
# 期望：节点 Product 10 / Category 5 / Rule 3 / Window 3 / Standard 9 / Order 3
#       关系 28 条，孤立节点 0，规则覆盖率 3/3，耗时 < 3 分钟

# 5) 浏览器验证
#    http://localhost:7474  账号 neo4j，口令见 .env
CALL db.schema.visualization()          # 应画出 6 节点 5 关系
```

跑通一条查询：

```cypher
:param product_id => 'P001'
// 粘贴 graph/queries/q_rule_1.cypher 全文 → hops=3、rule_ids=['R1']
// 把 P001 换成 P999 再跑 → 0 行、不报错（对应 E02）
```

## 5. 常用命令

| 场景 | 命令 |
| --- | --- |
| 静态校验种子数据 | `python graph/seed/check_seed.py [--verbose]` |
| 全量重建（幂等） | `python graph/init_graph.py --reset` |
| 增量刷新（不清库） | `python graph/init_graph.py` |
| 只做完整性校验 | `python graph/init_graph.py --verify-only` |
| 日志落到别处（E-4 用） | `python graph/init_graph.py --reset --log-dir deploy/logs` |
| 只用某份种子 | `python graph/init_graph.py --data-dir /path/to/seed` |
| 看日志 | `graph/logs/init_YYYYMMDD.log` |

脚本退出码：`0` 成功 / `1` 数据错误（csv 缺列、悬空外键、规则缺窗口等）/ `2` 连接失败（口令错、容器没起）。三个脚本都支持 `--help`。

## 6. 对外接口（A 侧只暴露这四个字段）

`graph_retrieve` 节点调 A-3 的查询，原样透传进 state：

| 字段 | 类型 | 取值示例 | 说明 |
| --- | --- | --- | --- |
| `path_nodes` | array\<string\> | `["Product:P001","Category:C_MOBILE","Rule:R1","Window:W_R1"]` | 元素格式 `Type:id` |
| `path_rels` | array\<string\> | `["BelongsTo","AppliesTo","HasWindow"]` | 关系类型名，长度 = `len(path_nodes) - 1` |
| `hops` | int | `3` 或 `4` | `节点数 = hops + 1` |
| `rule_ids` | array\<string\> | `["R1"]` | 升序 |

- 查不到规则 / 商品不存在 / 规则缺窗口 → **返回 0 行**，由 C 的 `graph_retrieve` 写 `error = E02`，四字段给 `[]` / `0`，不得报 500。
- 错误码 E01～E04 以 `common/error_codes.py` 为准，A 侧不写 state。
- 缺陷提示：契约四字段里没有 `is_non_human` / `threshold`，`decide` 判"人为破损"缺依据，v1.1 提案见 `graph/queries/query_notes.md` §9。

## 7. 验收对照（《第 1 周交付与验收清单》）

| 编号 | 交付物 | 位置 | 现场怎么验 |
| --- | --- | --- | --- |
| A-1 | 图谱 Schema | `graph/schema.cypher`、`graph/neo4j_schema.md` | 空库粘贴 schema 零报错；`CALL db.schema.visualization()` 出 6 节点 5 关系；抽 5 个属性与 `keys(n)` 对表 |
| A-2 | 种子数据 | `graph/seed/*.csv`、`check_seed.py` | 跑 `check_seed.py` 看 PASS；随机抽 2 条规则走"商品→品类→规则→窗口" |
| A-3 | 三条查询 | `graph/queries/q_rule_1..3.cypher`、`query_notes.md` | 各跑一次核 4 个字段名与 hops；传不存在的 `product_id` 看是否 0 行 |
| A-4 | 一键建图 + 报告 | `graph/init_graph.py`、`docs/graph_report.md` | `--reset` 重跑计时；比对报告数字与 `MATCH` 计数；确认无明文口令以外的密钥 |
| X-1 | 仓库规范 | 本文件、`Q&A.md`、`.gitignore`、`requirements.txt` | 看自查表四段；`git log` 有 ≥3 次带 `[A]` 的提交 |
| 一致性 | 枚举 5 值 / state 字段 / 跳数口径 / 返回结构 | 三处对照：`standards.csv`、`query_notes.md`、`confirm_list.md` | 现场搜一次"破损"看有无异写；跑一次查询看 hops |

运行截图在 `docs/screenshots/`，`docs/graph_report.md` 第 6 节会自动列出已就位的截图。

## 8. 已知限制

1. 图谱是自制演示数据，不代表任何真实平台售后政策；接真实业务要换规则口径并重标评测集。
2. `orders.csv` 不在验收清单规定的 5 张表内，是可选演示数据；不提供时 `Order` 节点为空，6 类节点可视化会少一类。
3. 5 个品类中 2 个无规则、10 个商品中 4 个查不到规则，评测集标注时要控制"无匹配规则"样本比例，否则失败分布会被 E02 拉偏。
4. 契约 v1.0 缺 `is_non_human` 的承载字段，`decide` 目前只能粗判（见第 6 节）。
5. 索引只有 2 个单属性索引；样本量 20 条无所谓，上共享实例前可补 `(s.rule_id, s.damage_type)` 组合索引。

## 9. 给接手的人

**第一天做什么**：按第 4 节跑通 → 打开 `docs/week1_selfcheck_yanghaobo.md` 看哪些还没做 → 翻 `confirm_list.md` 看哪些口径还悬着 → 再动代码。

**读文件顺序**（省时间）：

1. 本文第 1、3、6 节 —— 项目在解决什么、图长什么样、对外给什么；
2. `graph/neo4j_schema.md` —— 29 个属性、关系方向、跳数定义、待确认项；
3. `graph/queries/query_notes.md` —— 四条返回字段、真实输出、空结果语义、v1.1 提案；
4. `docs/graph_report.md` —— 当前库里的真实数字；
5. `Q&A.md` —— 遇到的坑基本都在里面。

**常见故障**：

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `AuthError` | `.env` 口令与容器不一致 | 用 `Q&A.md` 的"改密码"命令把容器口令改成 `.env` 里的值，或反过来改 `.env` |
| `ServiceUnavailable` | 容器没起好 | `docker ps` 看状态，Neo4j 首次启动要 20～40 秒 |
| `NEO4J_PASSWORD 未配置` | `.env` 被删或改坏 | 从 git 历史恢复：`git checkout HEAD -- .env` |
| 第 4 行/枚举 FAIL | csv 被 Excel 转存 | 另存为"CSV UTF-8"、无 BOM、无合并单元格，重跑 `check_seed.py` |
| 查询 0 行但不是坏事 | 该品类无规则（P003/P004/P009/P010） | 属 E02 场景，正常 |
| 报告数字与 Browser 不一致 | 用的是旧报告 | `python graph/init_graph.py --reset` 重新生成 |

**不要做的事**：不要手改 `docs/graph_report.md` 里的数字（下次运行会被覆盖）；不要把 `.env` 的口令换成真实生产凭据（本仓库是公开的）；不要给 `Standard` 增加第 6 种 `damage_type`（B/D 的枚举会全部对不上）。

## 10. 变更记录

| 日期 | 变更 | 提交 |
| --- | --- | --- |
| 2026-11-28 | 第 1 周 A-1～A-4 落地：Schema、种子数据、三条查询、一键建图与报告 | `[A]` 系列提交 |
| 2026-11-28 | 验收截图 3 张入库，报告第 6 节改为自动检测截图状态 | `[A]` |
| 2026-11-28 | 按《接口契约 v1.0》把 `path_nodes` 改为 `array<string>`（`Type:id`） | `[A]` |
| 2026-11-29 | 统一 Neo4j 演示口令并入库 `.env`，删除 `.env.example`；补 Q&A 与确认清单 | `[A]` |
