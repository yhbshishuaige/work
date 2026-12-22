# w4 七簇场景目录与新增标注建议（A 侧提案，NOT Gold）

> 生成：2026-12-22 14:45:41　|　脚本：`eval/w4/scenario_catalog.py`　|　图谱：w4 七簇 86/77
> 说明：`eval/input/tasks.json` 是 D/组长的 20 条正式标注，A 只读不改；本文件 8 条为新增簇的补图/标注建议，
> 供 B 生成对应图片、D 复核后决定是否并入正式评测集。

## 1. 七簇场景清单

| 簇 | 品类 | 触发商品 | 窗口 | 规则结论 | 窗口外结论 | 标准（damage_type / 非人为 / 阈值） |
| --- | --- | --- | --- | --- | --- | --- |
| R1 手机非人为破损退换 | C_MOBILE | P001 星海 X1 5G 手机、P002 星海 X1 Pro 手机 | 7 天 | 可退换 | 不可退换 | 裂痕/非人为/长度≥5mm 或影响显示；缺件/非人为/随机配件或机身边角缺失；包装破损/非人为/外包装破损且内部商品受损；污渍/人为/液体或外部污染视为人为 |
| R2 家电外观破损人工检测 | C_APPLIANCE | P003 沁风 1.5 匹变频空调、P004 沁风 10 公斤滚筒洗衣机 | 15 天 | 需人工 | 不可退换 | 无明显破损/人为/无可见破损转人工复核 |
| R3 服饰破损与污渍不予退换 | C_APPAREL | P005 轻岚 连帽卫衣、P006 轻岚 三防夹克 | 7 天 | 不可退换 | 不可退换 | 污渍/人为/油渍颜料等外部污染视为人为；缺件/非人为/拉链或纽扣等配件缺失 |
| R4 美妆非人为破损退换 | C_BEAUTY | P011 云栖 修护精华液、P012 云栖 丝绒口红 | 7 天 | 可退换 | 不可退换 | 裂痕/非人为/瓶身或外壳非人为开裂；缺件/非人为/正装或赠品配件缺失；包装破损/非人为/外包装破损且商品未拆封 |
| R5 家居破损仅补发不支持退换 | C_HOME | P013 素居 陶瓷保温杯、P014 素居 玻璃冷水壶 | 15 天 | 不可退换 | 不可退换 | 裂痕/非人为/陶瓷玻璃等材质非人为开裂；包装破损/非人为/外包装破损且内部商品受损 |
| R6 运动户外非人为破损退换 | C_SPORTS | P015 劲野 轻量跑鞋、P016 劲野 登山冲锋衣 | 15 天 | 可退换 | 不可退换 | 裂痕/非人为/鞋面或器材非人为开裂；缺件/非人为/随附配件或零件缺失；包装破损/非人为/外包装破损且内部商品受损 |
| R7 宠物用品破损人工复核 | C_PET | P017 喵宠 自动喂食器、P018 喵宠 宠物航空箱 | 7 天 | 需人工 | 不可退换 | 包装破损/非人为/外包装破损需人工核验内容物；无明显破损/人为/无可见破损转人工复核 |

## 2. 新增 8 条场景建议（2 条/新增簇；字段与 tasks.json 对齐）

| task_id | 订单 | 商品 | 签收天数 | 破损类型 | 期望答案 | hops | 规则 | 窗口/证据 | 判定依据 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| w4_001 | O20261221021 | P011 云栖 修护精华液 | 7 | 包装破损 | **可退换** | 4 | R4 | 7 天 / S_R4_pkg | 窗口内且命中 S_R4_pkg → 取 Rule.decision |
| w4_002 | O20261222022 | P012 云栖 丝绒口红 | 9 | 裂痕 | **不可退换** | 3 | R4 | 7 天 / null | signed_days 9 > window.days 7 → 取 outside_window_decision |
| w4_003 | O20261223023 | P013 素居 陶瓷保温杯 | 15 | 裂痕 | **不可退换** | 4 | R5 | 15 天 / S_R5_crack | 窗口内且命中 S_R5_crack → 取 Rule.decision |
| w4_004 | O20261224024 | P014 素居 玻璃冷水壶 | 16 | 包装破损 | **不可退换** | 3 | R5 | 15 天 / null | signed_days 16 > window.days 15 → 取 outside_window_decision |
| w4_005 | O20261225025 | P015 劲野 轻量跑鞋 | 8 | 缺件 | **可退换** | 4 | R6 | 15 天 / S_R6_missing | 窗口内且命中 S_R6_missing → 取 Rule.decision |
| w4_006 | O20261226026 | P016 劲野 登山冲锋衣 | 16 | 裂痕 | **不可退换** | 3 | R6 | 15 天 / null | signed_days 16 > window.days 15 → 取 outside_window_decision |
| w4_007 | O20261227027 | P017 喵宠 自动喂食器 | 0 | 包装破损 | **需人工** | 4 | R7 | 7 天 / S_R7_pkg | 窗口内且命中 S_R7_pkg → 取 Rule.decision |
| w4_008 | O20261228028 | P018 喵宠 宠物航空箱 | 8 | 无明显破损 | **不可退换** | 3 | R7 | 7 天 / null | signed_days 8 > window.days 7 → 取 outside_window_decision |

## 3. 逐条路径与补图说明

### w4_001　P011 云栖 修护精华液 · 包装破损
- query：美妆精华液外包装破损且商品未拆封，签收第 7 天，能退换吗？（订单号 O20261221021）
- 期望：可退换（hops=4，rule=R4）
- 路径：`Product:P011 → Category:C_BEAUTY → Rule:R4 → Window:W_R4 → Standard:S_R4_pkg`
- 证据：`{"standard_id": "S_R4_pkg", "damage_type": "包装破损", "is_non_human": true, "threshold": "外包装破损且商品未拆封"}`
- 补图说明：R4 美妆 7 天边界当天（第 7 天计窗口内），命中 S_R4_pkg，规则结论可退换；建议文件名 `w4_001.png`

### w4_002　P012 云栖 丝绒口红 · 裂痕
- query：口红瓶身有裂痕，签收已经 9 天，能退换吗？（订单号 O20261222022）
- 期望：不可退换（hops=3，rule=R4）
- 路径：`Product:P012 → Category:C_BEAUTY → Rule:R4 → Window:W_R4`
- 证据：`null`
- 补图说明：R4 超窗 9>7，3 跳只到窗口，结论取 outside_window_decision=不可退换；建议文件名 `w4_002.png`

### w4_003　P013 素居 陶瓷保温杯 · 裂痕
- query：陶瓷保温杯杯身有裂痕，签收正好第 15 天，能退换吗？（订单号 O20261223023）
- 期望：不可退换（hops=4，rule=R5）
- 路径：`Product:P013 → Category:C_HOME → Rule:R5 → Window:W_R5 → Standard:S_R5_crack`
- 证据：`{"standard_id": "S_R5_crack", "damage_type": "裂痕", "is_non_human": true, "threshold": "陶瓷玻璃等材质非人为开裂"}`
- 补图说明：R5 家居 15 天边界当天，命中 S_R5_crack，规则结论不可退换（仅补发）；建议文件名 `w4_003.png`

### w4_004　P014 素居 玻璃冷水壶 · 包装破损
- query：玻璃冷水壶外包装破损，签收已经 16 天，能退换吗？（订单号 O20261224024）
- 期望：不可退换（hops=3，rule=R5）
- 路径：`Product:P014 → Category:C_HOME → Rule:R5 → Window:W_R5`
- 证据：`null`
- 补图说明：R5 超窗 16>15，3 跳到窗口，取 outside_window_decision=不可退换；建议文件名 `w4_004.png`

### w4_005　P015 劲野 轻量跑鞋 · 缺件
- query：跑鞋随附配件缺失，签收 8 天，能退换吗？（订单号 O20261225025）
- 期望：可退换（hops=4，rule=R6）
- 路径：`Product:P015 → Category:C_SPORTS → Rule:R6 → Window:W_R6 → Standard:S_R6_missing`
- 证据：`{"standard_id": "S_R6_missing", "damage_type": "缺件", "is_non_human": true, "threshold": "随附配件或零件缺失"}`
- 补图说明：R6 运动 15 天窗口内，命中 S_R6_missing，规则结论可退换；建议文件名 `w4_005.png`

### w4_006　P016 劲野 登山冲锋衣 · 裂痕
- query：冲锋衣面料开裂，签收已经 16 天，能退换吗？（订单号 O20261226026）
- 期望：不可退换（hops=3，rule=R6）
- 路径：`Product:P016 → Category:C_SPORTS → Rule:R6 → Window:W_R6`
- 证据：`null`
- 补图说明：R6 超窗 16>15，3 跳到窗口，取 outside_window_decision=不可退换；建议文件名 `w4_006.png`

### w4_007　P017 喵宠 自动喂食器 · 包装破损
- query：自动喂食器外包装破损，刚签收当天，能退换吗？（订单号 O20261227027）
- 期望：需人工（hops=4，rule=R7）
- 路径：`Product:P017 → Category:C_PET → Rule:R7 → Window:W_R7 → Standard:S_R7_pkg`
- 证据：`{"standard_id": "S_R7_pkg", "damage_type": "包装破损", "is_non_human": true, "threshold": "外包装破损需人工核验内容物"}`
- 补图说明：R7 宠物 7 天窗口内，命中 S_R7_pkg，规则结论需人工（人工核验内容物）；建议文件名 `w4_007.png`

### w4_008　P018 喵宠 宠物航空箱 · 无明显破损
- query：宠物航空箱无可见破损，签收已经 8 天，能退换吗？（订单号 O20261228028）
- 期望：不可退换（hops=3，rule=R7）
- 路径：`Product:P018 → Category:C_PET → Rule:R7 → Window:W_R7`
- 证据：`null`
- 补图说明：R7 超窗 8>7；即使有无明显破损标准，也优先取 outside_window_decision=不可退换；建议文件名 `w4_008.png`

## 4. 复跑

```bash
python3 eval/w4/scenario_catalog.py
```
