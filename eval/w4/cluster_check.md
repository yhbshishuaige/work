# w4 七簇完整链路与查询回归（实测）

> 生成：2026-12-22 14:45:41　|　脚本：`eval/w4/cluster_check.py`　|　数据源：本机 Neo4j（w4 七簇 86/77）
> 口径：在 w3 基础上追加 R4–R7 四簇，既有 P001–P010 / R1–R3 / 20 笔订单 / 4 条 E02 保持不动。

## 1. 汇总

| 项 | 值 |
| --- | --- |
| 检查项 | 24 |
| 通过 | **24** |
| 失败 | **0** |
| 结论 | **PASS** |

## 2. 七簇完整链路清单

| 簇 | 规则 | 品类 | 商品 | 窗口 | 标准数 | 规则结论 | 代表 4 跳路径 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | 手机非人为破损退换 | C_MOBILE 手机数码 | P001、P002 | 7 天 | 4 | 可退换（窗口外 不可退换） | `Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_pkg` |
| R2 | 家电外观破损人工检测 | C_APPLIANCE 家用电器 | P003、P004 | 15 天 | 1 | 需人工（窗口外 不可退换） | `Product:P003 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2 → Standard:S_R2_none` |
| R3 | 服饰破损与污渍不予退换 | C_APPAREL 服饰鞋包 | P005、P006 | 7 天 | 2 | 不可退换（窗口外 不可退换） | `Product:P005 → Category:C_APPAREL → Rule:R3 → Window:W_R3 → Standard:S_R3_stain` |
| R4 | 美妆非人为破损退换 | C_BEAUTY 美妆个护 | P011、P012 | 7 天 | 3 | 可退换（窗口外 不可退换） | `Product:P011 → Category:C_BEAUTY → Rule:R4 → Window:W_R4 → Standard:S_R4_pkg` |
| R5 | 家居破损仅补发不支持退换 | C_HOME 家居日用 | P013、P014 | 15 天 | 2 | 不可退换（窗口外 不可退换） | `Product:P013 → Category:C_HOME → Rule:R5 → Window:W_R5 → Standard:S_R5_pkg` |
| R6 | 运动户外非人为破损退换 | C_SPORTS 运动户外 | P015、P016 | 15 天 | 3 | 可退换（窗口外 不可退换） | `Product:P015 → Category:C_SPORTS → Rule:R6 → Window:W_R6 → Standard:S_R6_pkg` |
| R7 | 宠物用品破损人工复核 | C_PET 宠物用品 | P017、P018 | 7 天 | 2 | 需人工（窗口外 不可退换） | `Product:P017 → Category:C_PET → Rule:R7 → Window:W_R7 → Standard:S_R7_pkg` |

## 3. 逐项检查

| # | 检查项 | 结论 | 说明 |
| --- | --- | --- | --- |
| 1 | 节点 Product = 18 | PASS | 实际 18 |
| 2 | 节点 Category = 9 | PASS | 实际 9 |
| 3 | 节点 Rule = 7 | PASS | 实际 7 |
| 4 | 节点 Window = 7 | PASS | 实际 7 |
| 5 | 节点 Standard = 17 | PASS | 实际 17 |
| 6 | 节点 Order = 28 | PASS | 实际 28 |
| 7 | 节点合计 = 86 | PASS | 实际 86 {'Product': 18, 'Category': 9, 'Rule': 7, 'Window': 7, 'Standard': 17, 'Order': 28} |
| 8 | 关系合计 = 77 | PASS | 实际 77 {'BelongsTo': 18, 'AppliesTo': 7, 'HasWindow': 7, 'HasStandard': 17, 'RefersTo': 28} |
| 9 | 孤立节点 = 0 | PASS | — |
| 10 | 规则为 R1–R7 共 7 条 | PASS | 实际 ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7'] |
| 11 | 簇 R1 完整链路（商品→品类→规则→窗口→标准） | PASS | 品类=C_MOBILE 商品=['P001', 'P002'] 标准=4 窗口=7天 代表路径=['Product:P001', 'Category:C_MOBILE', 'Rule:R1', 'Window:W_R1', 'Standard:S_R1_pkg'] |
| 12 | 簇 R2 完整链路（商品→品类→规则→窗口→标准） | PASS | 品类=C_APPLIANCE 商品=['P003', 'P004'] 标准=1 窗口=15天 代表路径=['Product:P003', 'Category:C_APPLIANCE', 'Rule:R2', 'Window:W_R2', 'Standard:S_R2_none'] |
| 13 | 簇 R3 完整链路（商品→品类→规则→窗口→标准） | PASS | 品类=C_APPAREL 商品=['P005', 'P006'] 标准=2 窗口=7天 代表路径=['Product:P005', 'Category:C_APPAREL', 'Rule:R3', 'Window:W_R3', 'Standard:S_R3_stain'] |
| 14 | 簇 R4 完整链路（商品→品类→规则→窗口→标准） | PASS | 品类=C_BEAUTY 商品=['P011', 'P012'] 标准=3 窗口=7天 代表路径=['Product:P011', 'Category:C_BEAUTY', 'Rule:R4', 'Window:W_R4', 'Standard:S_R4_pkg'] |
| 15 | 簇 R5 完整链路（商品→品类→规则→窗口→标准） | PASS | 品类=C_HOME 商品=['P013', 'P014'] 标准=2 窗口=15天 代表路径=['Product:P013', 'Category:C_HOME', 'Rule:R5', 'Window:W_R5', 'Standard:S_R5_pkg'] |
| 16 | 簇 R6 完整链路（商品→品类→规则→窗口→标准） | PASS | 品类=C_SPORTS 商品=['P015', 'P016'] 标准=3 窗口=15天 代表路径=['Product:P015', 'Category:C_SPORTS', 'Rule:R6', 'Window:W_R6', 'Standard:S_R6_pkg'] |
| 17 | 簇 R7 完整链路（商品→品类→规则→窗口→标准） | PASS | 品类=C_PET 商品=['P017', 'P018'] 标准=2 窗口=7天 代表路径=['Product:P017', 'Category:C_PET', 'Rule:R7', 'Window:W_R7', 'Standard:S_R7_pkg'] |
| 18 | q_rule_1 回归：14 个有规则商品 3 跳 / 4 个 E02 商品 0 行 | PASS | 有规则 14/14 |
| 19 | q_rule_2 回归：7 规则 × 17 标准 = 17 组 4 跳且标准一致；E02 商品仍空路径 | PASS | 覆盖组合 17/17 + E02 4×5 全通过 |
| 20 | q_rule_3 回归：7 簇全标准展开行数与标准数一致且均为 4 跳 | PASS | 17 条标准全部覆盖 |
| 21 | q_window 回归：7 条规则窗口天数与 outside_window_decision 来自图谱字段 | PASS | W_R1–W_R7 与种子一致 |
| 22 | q_evidence 回归：17 条标准四子字段与种子一致 | PASS | 17/17 一致 |
| 23 | 7 簇窗口边界 14/14：第 N 天 4 跳、第 N+1 天 3 跳（含边界） | PASS | R1–R7 每条规则 2 例全部 PASS |
| 24 | E02 保持：P007–P010 仍返回空路径 + error=E02 | PASS | 4/4 保持 E02 |

## 4. 七簇边界复测（第 N 天含边界 / 第 N+1 天窗口外）

| 簇 | 商品 | 破损类型 | 窗口 | 签收天数 | 期望 hops | 实测 hops | 证据 | outside_window_decision | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | P001 | 包装破损 | 7 | 7 | 4 | 4 | 有 | 不可退换 | PASS |
| R1 | P001 | 包装破损 | 7 | 8 | 3 | 3 | null | 不可退换 | PASS |
| R2 | P003 | 无明显破损 | 15 | 15 | 4 | 4 | 有 | 不可退换 | PASS |
| R2 | P003 | 无明显破损 | 15 | 16 | 3 | 3 | null | 不可退换 | PASS |
| R3 | P005 | 污渍 | 7 | 7 | 4 | 4 | 有 | 不可退换 | PASS |
| R3 | P005 | 污渍 | 7 | 8 | 3 | 3 | null | 不可退换 | PASS |
| R4 | P011 | 包装破损 | 7 | 7 | 4 | 4 | 有 | 不可退换 | PASS |
| R4 | P011 | 包装破损 | 7 | 8 | 3 | 3 | null | 不可退换 | PASS |
| R5 | P013 | 包装破损 | 15 | 15 | 4 | 4 | 有 | 不可退换 | PASS |
| R5 | P013 | 包装破损 | 15 | 16 | 3 | 3 | null | 不可退换 | PASS |
| R6 | P015 | 包装破损 | 15 | 15 | 4 | 4 | 有 | 不可退换 | PASS |
| R6 | P015 | 包装破损 | 15 | 16 | 3 | 3 | null | 不可退换 | PASS |
| R7 | P017 | 包装破损 | 7 | 7 | 4 | 4 | 有 | 不可退换 | PASS |
| R7 | P017 | 包装破损 | 7 | 8 | 3 | 3 | null | 不可退换 | PASS |

## 5. 复跑

```bash
python3 eval/w4/cluster_check.py --out-dir eval/w4
```
