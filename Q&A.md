# Q&A · 常见问题与标准答案

> 用途：验收现场被问、队友接手、新人复现，都先翻这里。
> 维护人：A　|　更新：2026-11-28　|　配套文档：`README.md`、`confirm_list.md`、`graph/queries/query_notes.md`
> **角色代号说明**（对应《分工说明总览表_调整版》）：**A** 图谱与数据工程 ｜ **B** 多模态感知 ｜ **C** 编排与工具层 ｜ **D** 评测与归因 ｜ **E** 部署与可观测性 ｜ **F** 集成与交付（D、F 为同一人）；**组长** 为分工表外的统筹角色。全文以代号指代成员。

---

## 一、环境与运行

### Q1. Neo4j 的地址、账号、口令是什么？

| 项 | 值 |
| --- | --- |
| URI | `bolt://localhost:7687`（Browser：`http://localhost:7474`） |
| 账号 | `neo4j` |
| 口令 | `bnasdkjfghaskljfhtywasl` |
| 数据库 | `neo4j` |

以上四项写在仓库根目录的 `.env` 里，`init_graph.py` 只从这里读，代码里没有硬编码。

**注意**：这是**本地演示口令**，不是生产凭据。本仓库是公开仓库，不要再往里放任何真实账号。

### Q2. 为什么 `.env` 也提交进仓库了？验收清单不是要求"仓库里搜不到密钥"吗？

这是本次的一个**明确取舍**：队友还没有仓库、需要开箱即用，所以把本地演示口令固化在 `.env` 里一起提交，同时删掉了 `.env.example`（两份内容完全一样，留着容易互相矛盾）。

验收时如果组长按"仓库里不得有真实密钥"逐字检查，会在这里命中 `NEO4J_PASSWORD=`。统一答复口径：**这是本机 docker 演示容器的口令，仅用于复现，不是任何真实系统的凭据**；如组长仍要求清空，把 `.env` 改回占位值并恢复 `.env.example` 即可，30 秒的操作。

### Q3. `docker run` 里的 `NEO4J_AUTH` 改了，为什么登录还是旧口令？

`NEO4J_AUTH` 只在**数据卷为空时**初始化一次。容器已经跑过之后再改这个变量无效，得直接改库里的用户口令：

```bash
# 方式一：容器内改（保留数据）
docker exec -it neo4j-zmt cypher-shell -u neo4j -p 旧口令 \
  "ALTER CURRENT USER SET PASSWORD FROM '旧口令' TO 'bnasdkjfghaskljfhtywasl'"

# 方式二：删容器重建（数据会丢，但种子数据可一键重灌）
docker rm -f neo4j-zmt
docker run -d --name neo4j-zmt -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/bnasdkjfghaskljfhtywasl neo4j:5.26-community
python graph/init_graph.py --reset
```

### Q4. 端口 7474 / 7687 被占用怎么办？

先看是谁占的：`docker ps --filter publish=7474`。如果已经有一个 Neo4j 容器在跑，直接复用它，别再起第二个；如果要共用别的库，改 `docker run -p 7475:7474 -p 7688:7687`，同时把 `.env` 的 `NEO4J_URI` 改成 `bolt://localhost:7688`。

### Q5. 一定要用 Docker 吗？

不一定。Neo4j Desktop 或本地安装的 5.26 Community 都行，只要 URI 是 `bolt://localhost:7687`、版本 5.x（Cypher 用了 5.x 语法，比如 `CREATE CONSTRAINT ... IF NOT EXISTS`）。镜像固定 `neo4j:5.26-community`，不要用 `latest`。

### Q6. 跑一次要多久？能重复跑吗？

- `check_seed.py`：< 1 秒，不连库。
- `init_graph.py --reset`：本机实测 **0.6～2.8 秒**（验收上限 3 分钟）。
- 幂等：schema 全 `IF NOT EXISTS`，数据全 `MERGE`，连跑两次计数不变（10/5/3/3/9/3，关系 28 条）。

### Q7. `--reset` 会不会把别人库里的数据删了？

不会。它会先 `CALL db.labels()` 取现有标签，与本项目 6 类标签（Product / Category / Rule / Window / Standard / Order）求交集，只 `DETACH DELETE` 交集内的节点，且会把每类要删的节点数打印出来。同库的其它标签不动。

### Q8. 脚本的退出码是什么意思？

`0` 成功；`1` 数据错误（csv 缺列、悬空外键、枚举写错、规则缺窗口/标准）；`2` 连接失败（口令错、容器没起、驱动没装）。CI 或跑批脚本可以直接判 `$?`。

---

## 二、数据模型

### Q9. 为什么只有 3 套规则、还有 2 个品类没规则？

3 套规则对应三种结论（R1 可退换 / R2 需人工 / R3 不可退换），刚好把 `decision` 的 3 个枚举覆盖全。`C_DIGITAL`、`C_FRESH` 故意不给规则，用来复现 **E02「无匹配规则」**——评测集需要这类边界样本。

代价：10 个商品里 4 个（P003/P004/P009/P010）查不到规则。第 2 周若要把评测集做成"5 品类 × 3 答案"，得补 2 套规则，见 `confirm_list.md`。

### Q10. `window_id` / `standard_id` 为什么不写在 csv 里？

验收清单规定 `windows.csv` 只有 `rule_id, days, start_from` 三列、`standards.csv` 只有四列，多写一列会被判"字段不符"。所以主键由脚本按固定规则生成：

- `Window.window_id = W_<rule_id>`，如 `W_R1`
- `Standard.standard_id = S_<rule_id>_<slug>`，slug 是 `裂痕→crack / 污渍→stain / 缺件→missing / 包装破损→package / 无明显破损→none`

好处是 slug 能反解出破损类型，`decide` 从 `Standard:S_R1_crack` 就能知道"这是裂痕"。

### Q11. `standards.csv` 里为什么会有"无明显破损"这一条？

它是**反例标准**：`is_non_human = false`，用来让"图上看不出来破损"的样本走到"需人工 / 正常售后"，而不是被误判成"可退换"。所以 5 个枚举值都必须有对应标准，缺一个就等于这个破损类型查不到规则。

### Q12. `path_nodes` 为什么是 `["Product:P001", ...]` 这种字符串，不是带属性的对象？

《接口契约 v1.0》§3 定死了 `array<string>`，元素格式 `Type:id`。属性不随路径返回，避免 state 里出现契约外的嵌套。代价是 `is_non_human` / `threshold` 取不到，已经作为 v1.1 提案写进 `graph/queries/query_notes.md` §9。

### Q13. 4 跳的时候 `path_nodes` 有 5 个节点，第 4 跳的起点不是 Window 吗？

图上 `Standard` 是 `Rule` 的第二条分支，不存在 `Window→Standard` 边。契约 §3.1 第 3 行写的是"商品 → 品类 → 规则 → 窗口 → 破损标准 = 4 跳"，所以 `path_nodes` 记的是**访问顺序**，`path_rels` 里列的关系类型（`HasStandard`）在图上真实存在。不变量：`节点数 = hops + 1`、`len(path_rels) = hops`。

### Q14. 查不到规则为什么返回 0 行而不是报错？

契约 §5 约定错误码由 C 的 `graph_retrieve` 写：S 层只负责"没有就说没有"。所以查询在"商品不存在 / 品类无规则 / 规则缺窗口"时一律返回 0 行，C 侧看到空结果就写 `error = E02`、四字段给 `[]` / `0`、`decision = 需人工`，不会 500。

### Q15. 为什么关系类型用 `BelongsTo` 而不是 `BELONGS_TO`？

验收清单 A-1 的原话是"节点/关系命名全部首字母大写的英文，禁中文名、禁空格"。UpperCamel 严格满足；全大写下划线虽然符合 Neo4j 社区惯例，但不满足"首字母大写"的字面要求。组内如需统一，以本仓库为准（已写进 `confirm_list.md`）。

### Q16. 孤立节点是怎么算的？现在是多少？

```cypher
MATCH (n) WHERE any(l IN labels(n) WHERE l IN $labels) AND NOT (n)--()
RETURN count(n) AS c
```

当前 **0**。每条种子数据都挂了关系：Product 挂 Category、Rule 挂 Category/Window/Standard、Order 挂 Product。

---

## 三、接口与验收

### Q17. A 侧对外到底给什么？

只给四个字段：`path_nodes`、`path_rels`、`hops`、`rule_ids`，外加回填 `category_id`。字段名与《接口契约 v1.0》§3 逐字一致，C 的 `graph_retrieve` 原样透传，不需要改名或展开。

### Q18. 三条查询为什么不是 R1/R2/R3 各一条？

三条是按**用途**切的：窗口判定（3 跳）、标准判定（4 跳）、完整证据链（3/4 跳自适应）。三条都通过 `Category-[:AppliesTo]->Rule` 自动定位规则，不硬编码商品 ID 也不硬编码规则 ID，所以合起来覆盖全部 3 套规则。逐条实测记录在 `query_notes.md` §8。

### Q19. 怎么证明三条查询"同一输入两次结果一致"？

查询里都写了 `ORDER BY r.rule_id`（`q_rule_2`/`q_rule_3` 再加 `s.damage_type`），实测 `q_rule_3` 对 P001 连跑两次返回完全相同的 4 行。脚本级断言也检查了四字段、类型、`hops` 与节点数的关系。

### Q20. 报告里的数字和我在 Browser 里查的不一样？

`docs/graph_report.md` 由 `init_graph.py` 在**每次执行后**重写，数字是当次实查结果。如果对不上，说明你看的是旧报告——重跑 `python graph/init_graph.py --reset` 再比。不要手改报告里的数字，下次运行会覆盖。

### Q21. 三张截图在哪、叫什么？

`docs/screenshots/` 下：`graph_visualization_20261128.png`、`graph_counts_20261128.png`、`graph_init_log_20261128.png`。命名规则是 `<模块>_<内容>_<日期>.png`，都带系统时间或窗口标题。报告第 6 节会自动检测这三张是否就位。

### Q22. 验收现场最可能被追问的三个点？

1. **幂等**：两次 `--reset` 后计数完全一致；
2. **空结果**：传 `P999` / `P003` 返回 0 行且不报错；
3. **跳数**：`hops` 只有 3 和 4，且 `节点数 = hops + 1`。

三个都能现场跑，30 秒内出结果。

---

## 四、协作与提交

### Q23. 提交信息有什么规矩？

`feat/fix/docs/chore` 前缀 + 中文描述 + **`[A]` 角色代号署名**，例：

```
feat: 图谱 Schema 与 5 品类 10 商品 3 套规则种子数据 [A]
```

本周要求每人 ≥3 次有意义的提交。查看：`git log --oneline`。

### Q24. 队友没有仓库，怎么协作？

目前本仓库（`github.com/yhbshishuaige/work`）是公开的，所有人可以 clone 读、按 `confirm_list.md` 对齐口径。等组长建好统一仓库后，把 `graph/`、`docs/`、`README.md`、`Q&A.md`、`confirm_list.md`、`.gitignore`、`requirements.txt`、`.env` 原样拷过去即可，目录结构不用改。

### Q25. 我和队友的口径不一致怎么办？

先看 `confirm_list.md`：里面每个条目都写了"我的口径 / 请你这边怎么做 / 不按此做的后果"。A 侧的命名与格式已按这张表冻结，**优先让其它模块适配 A**，这样图谱代码不用动；确实要改的，改完必须同步 `query_notes.md` 与 `neo4j_schema.md §7` 的待确认项。

### Q26. 第 2 周 A 还要做什么？

按分工表：支撑图谱检索节点（确保返回路径而不是扁平结果）、完成图谱数据校验、搭建**纯向量 RAG 基线库**（规则切片入向量库），并从第 3 周起牵头"图谱路径错误""多跳断裂"两类失败归因。基线库的切片与返回格式还没定，属于需要先议的事，见 `confirm_list.md` 最后一节。

---

## 五、故障速查

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `AuthError: unauthorized` | 口令不一致 | 见 Q3，改容器口令或改 `.env` |
| `ServiceUnavailable` | 容器没起好 / 端口错 | `docker ps`、等 20～40 秒、查 `.env` 端口 |
| `NEO4J_PASSWORD 未配置` | `.env` 丢了 | `git checkout HEAD -- .env` |
| `check_seed.py` 第 4 项 FAIL | 行数不对（Excel 存过、有合并单元格） | 另存为 CSV UTF-8 无 BOM，重跑 |
| 第 6 项 FAIL | `damage_type` 写成"破损""裂痕破损"等 | 只能 5 个冻结值，逐字改 |
| 第 7 项 FAIL | 悬空外键（category_id / rule_id / product_id 对不上） | 按提示行号补上游数据 |
| `ModuleNotFoundError: neo4j` | 没装依赖 | `python -m pip install -r requirements.txt` |
| Browser 里图是空的 | 还没灌数，或跑的是 `--verify-only` | `python graph/init_graph.py --reset` |
| 查询 0 行 | 该品类无规则（P003/P004/P009/P010） | 正常，对应 E02 |
| 截图没被报告识别 | 文件名不符合 `graph_<内容>_<日期>.png` | 按 Q21 的命名放回 `docs/screenshots/` |
