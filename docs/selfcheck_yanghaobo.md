# 第 2 周 A 侧自查表（A / 图谱与数据工程）

> 周次：w2（2026-12-01 ~ 2026-12-06）　|　交付目录：`work2/pi/`（待合并进主库）　|　接口基准：《接口契约 v1.1》
> 本表只记录可复跑的证据；命令均在仓库根（本目录）执行。**尚未推送主库，等确认后再合。**
> 角色代号：A 图谱与数据工程 ｜ B 多模态感知 ｜ C 编排与工具层 ｜ D 评测与归因 ｜ E 部署与可观测性 ｜ F 集成与交付（D/F 同一人）。

## 1. 已完成（逐项对应第二周清单）

| 编号 | 交付物 | 文件 | 实测证据 |
| --- | --- | --- | --- |
| A2-1 | 图谱检索节点支撑 | `graph/retrieval.py`、`q_rule_1..3`、`q_window`、`q_evidence`、`query_notes.md` | `retrieval.py --self-test` → **10/10 PASS**；P999/P007 → 空数组 + E02；两次一致；多标签取最严重；`signed_days=9` 返回 3 跳、`=7` 返回 4 跳 |
| A2-2 | 订单扩到 10 笔 | `graph/seed/orders.csv`、`check_seed.py` | `check_seed.py` → **10 项 PASS**，退出码 0；R1/R2/R3 窗口内外 + 7/15 天边界全覆盖；`pay_time` 全部含 `+08:00` |
| A2-3 | 完整性校验与报告 | `graph/verify_week2.py`、`docs/graph_report.md`、`docs/screenshots/`、`docs/verify_week2.json` | `verify_week2.py` → **16/16 PASS**；**38 节点 / 33 关系**（28+N / 23+N）、孤立 0、覆盖 3/3、订单外键 0 悬空 |
| A2-4 | 纯向量 RAG 基线 | `graph/baseline/`、`docs/vector_baseline.md`、`eval/vector_baseline_*` | 7 个 chunk（R1 4 / R2 1 / R3 2）；20 条全部出 top-5；有规则 16 条：**hit@1 9/16、hit@5 12/16、MRR 0.6187** |
| A2-5 | 容器内初始化适配 | `graph/init_graph.py`、`docker-entrypoint.sh`、`deploy/`、`docs/container_init.md` | compose 起库后 `init-data` 自动灌数、退出码 0；两次 `--reset` 均 38/33；口令只读环境变量；`--wait` 轮询探活 |
| A2-6 | 标注路径核验 | `eval/path_check.py|md|csv|json` | **20/20 通过**（按组长要求以标注为准对齐 seed 后）；hops 分布 `4:8 / 3:8 / 0:4` 与 gold 完全一致 |
| X2-1 | 环境与自检 | `requirements.txt`、`graph/requirements.txt`、本表 | 依赖锁定 `neo4j==5.28.8`、`python-dotenv==1.2.4`；`.env` 按团队约定入库（含演示口令）；`confirm_list.md` 已升 v1.1 |
| 验收演示 | 给组长的一键演示 | `eval/a2_acceptance_demo.py`、`docs/a2_acceptance_demo.md` | 一键 **10 项 PASS**，覆盖 A2-1/A2-2/A2-3/A2-4 |

### 1.1 复跑命令（验收可整段执行）

```bash
python graph/seed/check_seed.py                 # 10/10 PASS，退出码 0
python graph/init_graph.py --reset              # 38 节点 / 33 关系，孤立 0
python graph/verify_week2.py                    # 16/16 PASS
python graph/retrieval.py --self-test           # 10/10 PASS
python eval/path_check.py                       # 20/20 通过
python graph/baseline/build_index.py            # 7 个 chunk
python graph/baseline/run_tasks.py              # hit@1 9/16，hit@5 12/16
python eval/a2_acceptance_demo.py               # 10/10 PASS
```

### 1.2 与 D2-1 标注对齐的变更（2026-12-06）

组长 `tasks.json` 与第 1 周 seed 是两套目录，中期核验 9/20；按"以标注为准"调整后：

| 变更 | 前 | 后 |
| --- | --- | --- |
| 品类 | `C_CLOTHING` | `C_APPAREL` |
| P003/P004 | 笔记本 / 平板（C_DIGITAL） | 空调 / 洗衣机（C_APPLIANCE） |
| P005/P006 | 空气炸锅 / 电饭煲（C_APPLIANCE） | 卫衣 / 夹克（C_APPAREL） |
| 标准 slug | `S_R1_package` | `S_R1_pkg` |
| 标准条数 | 9（R1 4 / R2 3 / R3 2） | **7**（R1 4 / R2 1 / R3 2） |
| `Rule` 属性 | 无窗口外结论 | 新增 `outside_window_decision = 不可退换`（与 t_004/t_015 标注一致） |
| 规模 | 40 节点 / 35 关系 | **38 节点 / 33 关系** |
| 路径核验 | 9/20 | **20/20** |

第 1 周的报告与截图是当周汇报证据，**不重拍**；当前数据口径以 `docs/graph_report.md` 为准。

## 2. 未完成 / 未做

| 项 | 状态 | 说明 |
| --- | --- | --- |
| 接口 v1.1 已读截图 | 未做 | `docs/week2_acceptance/read_v11_yanghaobo.png`；需本人确认已读后截屏 |
| 日报三行 | 未发 | 本人不在群里；模板见第 7 节，确认后可照发 |
| E02 样本缺 `product_id` | 等 D 定 | t_017–t_020 `gold_path=[]`，只能按品类级复核 |
| `C_DIGITAL` / `C_FRESH` 补规则 | 未做 | 第 2 周清单未要求；补了会改变 E02 分布，属第 3 周可选项 |
| 统一主库合并 | 等组长 | E2-4 要求并入统一主库；A 侧已按 7 个固定目录落位，随时可拷 |

## 3. 卡在等谁（点名到人）

| 等谁 | 需要什么（对应 `confirm_list.md` 编号） | 影响 |
| --- | --- | --- |
| D | `D-04` E02 样本是否加 `product_id`；`D-07` `rule_evidence=null` 的失败归类；v1.2 补一句"窗口外优先取 `outside_window_decision`"（v1.1 §8.1 原文是 null 一律需人工） | 评测答案与策略会对不上 |
| C | `C-02` 喂 `validate_path` 用 `retrieve_path()`；`C-05` 窗口外取 `outside_window_decision` 而不是硬编码；`C-06` 标准未覆盖 ≠ E02 | 联调时字段/语义对不上 |
| B | `B-02` 多标签把最严重的放第 0 位；`B-01` 枚举逐字 | 取错标签 → 命中错标准 |
| E | `E-02` compose 的 `.env` 必须和 compose 文件同目录（实测踩过）；`E-08` 容器内按 38/33 对 | 容器起不来或数字被判不符 |
| 组长 | `S-01` 清单上的 33/28 与 40/35 都作废，改 38/33；`S-04` tasks.json 定稿；`S-06` 统一仓库地址 | 验收口径不清 |

## 4. 下周风险

1. **基线指标下降**（hit@5 93.75% → 75%）是 R2 只剩 1 条标准导致的。第 3 周对照实验必须写清"两组共用 7 条标准"，否则会被质疑对照组条件不一致。
2. **`D2-3` 的 v1.1 还没五人签字**：`rule_evidence` 已按 v1.1 实现，若后续字段再变，`retrieval.py`、`q_evidence`、`query_notes`、`Q&A` 都要跟着改。
3. **仓库里的 `.env` 含演示口令**：公开仓库能直接看到；若验收按"无密钥"字面判定，需要当场改成占位值。

## 5. 证据清单

| 证据 | 位置 |
| --- | --- |
| 建图报告（38/33、订单窗口覆盖、路径抽样、截图索引） | `docs/graph_report.md` |
| 16 项机器校验结果 | `docs/verify_week2.json` |
| 路径核验 20 条 | `eval/path_check.md`、`path_check.csv`、`path_check.json` |
| 基线批量结果 | `eval/vector_baseline_top5.jsonl`、`vector_baseline_summary.json` |
| 验收演示日志 | `docs/a2_acceptance_demo_*.log` |
| 容器内执行证据 | `docs/container_report.md`、`docs/container_compose_run_20261206.log`、`deploy/logs/init_20261206.log` |
| 当周截图（w2 口径 40/35，历史） | `docs/screenshots/*_20261206.png` |

## 6. 交接提醒

- 本目录按主库 7 个固定目录落位（`graph/`、`eval/`、`docs/`、`deploy/`），合并时直接覆盖同名文件即可；`eval/input/tasks.json` 是只读副本，**不要覆盖组长的 `eval/tasks.json`**。
- 合并前把 `.gitignore` 换成含"放行 `.env`、排除日志/缓存"的版本；`log` 类证据如果要在仓库里保留，改成 `.txt` 或加例外规则。
- 提交信息带 `[A]`：`feat: ... [A]`、`docs: ... [A]`。

## 7. 日报模板（三行）

```
今日：按 D2-1 对齐 seed（C_APPAREL / pkg / 7 条标准 / outside_window_decision），路径核验 20/20，验收演示 10/10
明日：更新 README/Q&A/confirm_list，准备合入主库
卡点：v1.1 §8.1 的“null 一律需人工”需要 D 在 v1.2 补“窗口外优先”；compose 的 .env 位置需 E 注意
```
