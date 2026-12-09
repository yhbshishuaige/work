# 窗口边界 case 实测（第 N 天含边界 / 第 N+1 天窗口外）

> 生成：2026-12-08 20:16:29　|　脚本：`eval/w3/boundary_cases.py`　|　实例：`bolt://localhost:7687`
> 口径：`signed_days > window.days` 才算窗口外（第 N 天=窗口内）；窗口外结论取 `Rule.outside_window_decision`，不硬编码。

| case | 商品 | 破损 | 签收天数 | 期望 hops | 实测 hops | 证据 | error | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B01 | P001 | 裂痕 | 6 | 4 | 4 | S_R1_crack | None | PASS |
| B02 | P001 | 裂痕 | 7 | 4 | 4 | S_R1_crack | None | PASS |
| B03 | P001 | 裂痕 | 8 | 3 | 3 | null | None | PASS |
| B04 | P002 | 裂痕 | 9 | 3 | 3 | null | None | PASS |
| B05 | P003 | 包装破损 | 14 | 3 | 3 | null | None | PASS |
| B06 | P003 | 缺件 | 15 | 3 | 3 | null | None | PASS |
| B07 | P003 | 缺件 | 16 | 3 | 3 | null | None | PASS |
| B08 | P004 | 无明显破损 | 15 | 4 | 4 | S_R2_none | None | PASS |
| B09 | P005 | 裂痕 | 7 | 3 | 3 | null | None | PASS |
| B10 | P005 | 裂痕 | 8 | 3 | 3 | null | None | PASS |
| B11 | P006 | 无明显破损 | 2 | 3 | 3 | null | None | PASS |
| B12 | P007 | 裂痕 | 30 | 0 | 0 | null | E02 | PASS |

## 逐例证据

### B01　PASS　R1 窗口内（7-1 天）→ 4 跳取标准
- 实跑路径：`Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_crack`
- rule_evidence：`{"standard_id": "S_R1_crack", "damage_type": "裂痕", "is_non_human": true, "threshold": "长度≥5mm 或影响显示"}`
- 窗口（q_window 实查）：`{"window_id": "W_R1", "days": 7, "start_from": "签收", "outside_window_decision": "不可退换"}`

### B02　PASS　R1 第 7 天=边界当天，含边界 → 4 跳（对应 t_003/t_006 题面）
- 实跑路径：`Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_crack`
- rule_evidence：`{"standard_id": "S_R1_crack", "damage_type": "裂痕", "is_non_human": true, "threshold": "长度≥5mm 或影响显示"}`
- 窗口（q_window 实查）：`{"window_id": "W_R1", "days": 7, "start_from": "签收", "outside_window_decision": "不可退换"}`

### B03　PASS　R1 第 8 天=窗口外第 1 天 → 3 跳，结论取 outside_window_decision
- 实跑路径：`Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1`
- rule_evidence：`null`
- 窗口（q_window 实查）：`{"window_id": "W_R1", "days": 7, "start_from": "签收", "outside_window_decision": "不可退换"}`

### B04　PASS　R1 第 9 天窗口外（对应 t_004 题面）
- 实跑路径：`Product:P002 → Category:C_MOBILE → Rule:R1 → Window:W_R1`
- rule_evidence：`null`
- 窗口（q_window 实查）：`{"window_id": "W_R1", "days": 7, "start_from": "签收", "outside_window_decision": "不可退换"}`

### B05　PASS　R2 第 14 天窗口内，但家电无包装破损标准 → 3 跳+证据 null（标准未覆盖，非窗口外）
- 实跑路径：`Product:P003 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`
- rule_evidence：`null`
- 窗口（q_window 实查）：`{"window_id": "W_R2", "days": 15, "start_from": "签收", "outside_window_decision": "不可退换"}`

### B06　PASS　R2 第 15 天=边界当天，窗口内；家电缺件无标准 → 3 跳（对应 t_010 题面）
- 实跑路径：`Product:P003 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`
- rule_evidence：`null`
- 窗口（q_window 实查）：`{"window_id": "W_R2", "days": 15, "start_from": "签收", "outside_window_decision": "不可退换"}`

### B07　PASS　R2 第 16 天=窗口外第 1 天 → 3 跳，结论取 outside_window_decision
- 实跑路径：`Product:P003 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`
- rule_evidence：`null`
- 窗口（q_window 实查）：`{"window_id": "W_R2", "days": 15, "start_from": "签收", "outside_window_decision": "不可退换"}`

### B08　PASS　R2 第 15 天边界当天 + 家电唯一标准（无明显破损）→ 4 跳
- 实跑路径：`Product:P004 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2 → Standard:S_R2_none`
- rule_evidence：`{"standard_id": "S_R2_none", "damage_type": "无明显破损", "is_non_human": false, "threshold": "无可见破损转人工复核"}`
- 窗口（q_window 实查）：`{"window_id": "W_R2", "days": 15, "start_from": "签收", "outside_window_decision": "不可退换"}`

### B09　PASS　R3 第 7 天边界当天，窗口内；服饰裂痕无标准 → 3 跳+证据 null
- 实跑路径：`Product:P005 → Category:C_APPAREL → Rule:R3 → Window:W_R3`
- rule_evidence：`null`
- 窗口（q_window 实查）：`{"window_id": "W_R3", "days": 7, "start_from": "签收", "outside_window_decision": "不可退换"}`

### B10　PASS　R3 第 8 天窗口外 → 3 跳（对应 t_015 题面），结论取 outside_window_decision
- 实跑路径：`Product:P005 → Category:C_APPAREL → Rule:R3 → Window:W_R3`
- rule_evidence：`null`
- 窗口（q_window 实查）：`{"window_id": "W_R3", "days": 7, "start_from": "签收", "outside_window_decision": "不可退换"}`

### B11　PASS　R3 窗口内但服饰无'无明显破损'标准 → 3 跳（对应 t_016 题面）
- 实跑路径：`Product:P006 → Category:C_APPAREL → Rule:R3 → Window:W_R3`
- rule_evidence：`null`
- 窗口（q_window 实查）：`{"window_id": "W_R3", "days": 7, "start_from": "签收", "outside_window_decision": "不可退换"}`

### B12　PASS　C_DIGITAL 无规则 → 空路径+E02（对应 t_017 场景，不崩不 500）
- 实跑路径：`[]`
- rule_evidence：`null`
- 窗口（q_window 实查）：`null`

## 汇总：12/12 PASS
