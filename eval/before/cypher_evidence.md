# 失败样本 Cypher 查询执行证据（路径匹配 / 不匹配）

> 生成：2026-12-08 19:54:15　|　脚本：`eval/w3/cypher_evidence.py`
> 实例：`bolt://localhost:7687`（本机 neo4j-zmt 容器）
> 参考日：2026-11-28；tasks.json 只读，sha256 前 16 位见 path_check.json

## 1. 20 条标注样本逐边 MATCH（匹配侧全量证据）

### t_001
- query：屏幕有明显裂痕，用了三天就坏了，能退换吗？（订单号 O20261129001）
- gold_path：`Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_crack`
- `Product:P001 -[BelongsTo]-> Category:C_MOBILE` → **匹配**（1 行）
- `Category:C_MOBILE -[AppliesTo]-> Rule:R1` → **匹配**（1 行）
- `Rule:R1 -[HasWindow]-> Window:W_R1` → **匹配**（1 行）
- `Rule:R1 -[HasStandard]-> Standard:S_R1_crack` → **匹配**（1 行）
- retrieve(product_id=P001, damage_type=裂痕, signed_days=None)：hops=4 error=None → 与 gold **一致**
  - 实跑 path：`Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_crack`

### t_002
- query：开箱发现配件缺件，包装里少了充电头，能退换吗？（订单号 O20261130002）
- gold_path：`Product:P002 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_missing`
- `Product:P002 -[BelongsTo]-> Category:C_MOBILE` → **匹配**（1 行）
- `Category:C_MOBILE -[AppliesTo]-> Rule:R1` → **匹配**（1 行）
- `Rule:R1 -[HasWindow]-> Window:W_R1` → **匹配**（1 行）
- `Rule:R1 -[HasStandard]-> Standard:S_R1_missing` → **匹配**（1 行）
- retrieve(product_id=P002, damage_type=缺件, signed_days=None)：hops=4 error=None → 与 gold **一致**
  - 实跑 path：`Product:P002 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_missing`

### t_003
- query：外包装被压破了，机器还没拆，签收第 7 天，能退换吗？（订单号 O20261128003）
- gold_path：`Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_pkg`
- `Product:P001 -[BelongsTo]-> Category:C_MOBILE` → **匹配**（1 行）
- `Category:C_MOBILE -[AppliesTo]-> Rule:R1` → **匹配**（1 行）
- `Rule:R1 -[HasWindow]-> Window:W_R1` → **匹配**（1 行）
- `Rule:R1 -[HasStandard]-> Standard:S_R1_pkg` → **匹配**（1 行）
- retrieve(product_id=P001, damage_type=包装破损, signed_days=7)：hops=4 error=None → 与 gold **一致**
  - 实跑 path：`Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_pkg`

### t_004
- query：手机屏幕有裂痕，签收已经 9 天了，还能退换吗？（订单号 O20261125004）
- gold_path：`Product:P002 → Category:C_MOBILE → Rule:R1 → Window:W_R1`
- `Product:P002 -[BelongsTo]-> Category:C_MOBILE` → **匹配**（1 行）
- `Category:C_MOBILE -[AppliesTo]-> Rule:R1` → **匹配**（1 行）
- `Rule:R1 -[HasWindow]-> Window:W_R1` → **匹配**（1 行）
- retrieve(product_id=P002, damage_type=裂痕, signed_days=9)：hops=3 error=None → 与 gold **一致**
  - 实跑 path：`Product:P002 → Category:C_MOBILE → Rule:R1 → Window:W_R1`

### t_005
- query：机身有液体进过的污渍，可能是自己洒了饮料，能退换吗？（订单号 O20261130005）
- gold_path：`Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_stain`
- `Product:P001 -[BelongsTo]-> Category:C_MOBILE` → **匹配**（1 行）
- `Category:C_MOBILE -[AppliesTo]-> Rule:R1` → **匹配**（1 行）
- `Rule:R1 -[HasWindow]-> Window:W_R1` → **匹配**（1 行）
- `Rule:R1 -[HasStandard]-> Standard:S_R1_stain` → **匹配**（1 行）
- retrieve(product_id=P001, damage_type=污渍, signed_days=None)：hops=4 error=None → 与 gold **一致**
  - 实跑 path：`Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_stain`

### t_006
- query：后盖裂痕，签收正好第 7 天，能退换吗？（订单号 O20261128006）
- gold_path：`Product:P002 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_crack`
- `Product:P002 -[BelongsTo]-> Category:C_MOBILE` → **匹配**（1 行）
- `Category:C_MOBILE -[AppliesTo]-> Rule:R1` → **匹配**（1 行）
- `Rule:R1 -[HasWindow]-> Window:W_R1` → **匹配**（1 行）
- `Rule:R1 -[HasStandard]-> Standard:S_R1_crack` → **匹配**（1 行）
- retrieve(product_id=P002, damage_type=裂痕, signed_days=7)：hops=4 error=None → 与 gold **一致**
  - 实跑 path：`Product:P002 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_crack`

### t_007
- query：刚收到两天屏幕就有裂痕，不是我摔的，能退换吗？（订单号 O20261203007）
- gold_path：`Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_crack`
- `Product:P001 -[BelongsTo]-> Category:C_MOBILE` → **匹配**（1 行）
- `Category:C_MOBILE -[AppliesTo]-> Rule:R1` → **匹配**（1 行）
- `Rule:R1 -[HasWindow]-> Window:W_R1` → **匹配**（1 行）
- `Rule:R1 -[HasStandard]-> Standard:S_R1_crack` → **匹配**（1 行）
- retrieve(product_id=P001, damage_type=裂痕, signed_days=None)：hops=4 error=None → 与 gold **一致**
  - 实跑 path：`Product:P001 → Category:C_MOBILE → Rule:R1 → Window:W_R1 → Standard:S_R1_crack`

### t_008
- query：空调外壳有裂痕，签收 10 天，能退换吗？（订单号 O20261124008）
- gold_path：`Product:P003 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`
- `Product:P003 -[BelongsTo]-> Category:C_APPLIANCE` → **匹配**（1 行）
- `Category:C_APPLIANCE -[AppliesTo]-> Rule:R2` → **匹配**（1 行）
- `Rule:R2 -[HasWindow]-> Window:W_R2` → **匹配**（1 行）
- retrieve(product_id=P003, damage_type=裂痕, signed_days=10)：hops=3 error=None → 与 gold **一致**
  - 实跑 path：`Product:P003 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`

### t_009
- query：洗衣机包装箱破损，机器还没安装，签收 14 天，能退换吗？（订单号 O20261120009）
- gold_path：`Product:P004 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`
- `Product:P004 -[BelongsTo]-> Category:C_APPLIANCE` → **匹配**（1 行）
- `Category:C_APPLIANCE -[AppliesTo]-> Rule:R2` → **匹配**（1 行）
- `Rule:R2 -[HasWindow]-> Window:W_R2` → **匹配**（1 行）
- retrieve(product_id=P004, damage_type=包装破损, signed_days=14)：hops=3 error=None → 与 gold **一致**
  - 实跑 path：`Product:P004 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`

### t_010
- query：安装时发现少了排水管，签收第 15 天，能退换吗？（订单号 O20261120010）
- gold_path：`Product:P003 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`
- `Product:P003 -[BelongsTo]-> Category:C_APPLIANCE` → **匹配**（1 行）
- `Category:C_APPLIANCE -[AppliesTo]-> Rule:R2` → **匹配**（1 行）
- `Rule:R2 -[HasWindow]-> Window:W_R2` → **匹配**（1 行）
- retrieve(product_id=P003, damage_type=缺件, signed_days=15)：hops=3 error=None → 与 gold **一致**
  - 实跑 path：`Product:P003 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`

### t_011
- query：内筒有明显污渍，签收 8 天，能退换吗？（订单号 O20261126011）
- gold_path：`Product:P004 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`
- `Product:P004 -[BelongsTo]-> Category:C_APPLIANCE` → **匹配**（1 行）
- `Category:C_APPLIANCE -[AppliesTo]-> Rule:R2` → **匹配**（1 行）
- `Rule:R2 -[HasWindow]-> Window:W_R2` → **匹配**（1 行）
- retrieve(product_id=P004, damage_type=污渍, signed_days=8)：hops=3 error=None → 与 gold **一致**
  - 实跑 path：`Product:P004 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`

### t_012
- query：室内机面板裂了，签收 12 天，怎么处理？（订单号 O20261122012）
- gold_path：`Product:P003 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`
- `Product:P003 -[BelongsTo]-> Category:C_APPLIANCE` → **匹配**（1 行）
- `Category:C_APPLIANCE -[AppliesTo]-> Rule:R2` → **匹配**（1 行）
- `Rule:R2 -[HasWindow]-> Window:W_R2` → **匹配**（1 行）
- retrieve(product_id=P003, damage_type=裂痕, signed_days=12)：hops=3 error=None → 与 gold **一致**
  - 实跑 path：`Product:P003 → Category:C_APPLIANCE → Rule:R2 → Window:W_R2`

### t_013
- query：卫衣上有大片油渍，洗不掉，签收 3 天，能退换吗？（订单号 O20261201013）
- gold_path：`Product:P005 → Category:C_APPAREL → Rule:R3 → Window:W_R3 → Standard:S_R3_stain`
- `Product:P005 -[BelongsTo]-> Category:C_APPAREL` → **匹配**（1 行）
- `Category:C_APPAREL -[AppliesTo]-> Rule:R3` → **匹配**（1 行）
- `Rule:R3 -[HasWindow]-> Window:W_R3` → **匹配**（1 行）
- `Rule:R3 -[HasStandard]-> Standard:S_R3_stain` → **匹配**（1 行）
- retrieve(product_id=P005, damage_type=污渍, signed_days=3)：hops=4 error=None → 与 gold **一致**
  - 实跑 path：`Product:P005 → Category:C_APPAREL → Rule:R3 → Window:W_R3 → Standard:S_R3_stain`

### t_014
- query：夹克少了拉链头，签收 5 天，能退换吗？（订单号 O20261130014）
- gold_path：`Product:P006 → Category:C_APPAREL → Rule:R3 → Window:W_R3 → Standard:S_R3_missing`
- `Product:P006 -[BelongsTo]-> Category:C_APPAREL` → **匹配**（1 行）
- `Category:C_APPAREL -[AppliesTo]-> Rule:R3` → **匹配**（1 行）
- `Rule:R3 -[HasWindow]-> Window:W_R3` → **匹配**（1 行）
- `Rule:R3 -[HasStandard]-> Standard:S_R3_missing` → **匹配**（1 行）
- retrieve(product_id=P006, damage_type=缺件, signed_days=5)：hops=4 error=None → 与 gold **一致**
  - 实跑 path：`Product:P006 → Category:C_APPAREL → Rule:R3 → Window:W_R3 → Standard:S_R3_missing`

### t_015
- query：卫衣下摆撕裂，签收 8 天，能退换吗？（订单号 O20261126015）
- gold_path：`Product:P005 → Category:C_APPAREL → Rule:R3 → Window:W_R3`
- `Product:P005 -[BelongsTo]-> Category:C_APPAREL` → **匹配**（1 行）
- `Category:C_APPAREL -[AppliesTo]-> Rule:R3` → **匹配**（1 行）
- `Rule:R3 -[HasWindow]-> Window:W_R3` → **匹配**（1 行）
- retrieve(product_id=P005, damage_type=裂痕, signed_days=8)：hops=3 error=None → 与 gold **一致**
  - 实跑 path：`Product:P005 → Category:C_APPAREL → Rule:R3 → Window:W_R3`

### t_016
- query：夹克不喜欢颜色了，签收 2 天，能退换吗？（订单号 O20261202016）
- gold_path：`Product:P006 → Category:C_APPAREL → Rule:R3 → Window:W_R3`
- `Product:P006 -[BelongsTo]-> Category:C_APPAREL` → **匹配**（1 行）
- `Category:C_APPAREL -[AppliesTo]-> Rule:R3` → **匹配**（1 行）
- `Rule:R3 -[HasWindow]-> Window:W_R3` → **匹配**（1 行）
- retrieve(product_id=P006, damage_type=无明显破损, signed_days=2)：hops=3 error=None → 与 gold **一致**
  - 实跑 path：`Product:P006 → Category:C_APPAREL → Rule:R3 → Window:W_R3`

### t_017
- query：耳机充电仓有裂痕，签收 30 天，能退换吗？（订单号 O20261201017）
- gold_path：`[]（E02 样本，标注未给 product_id）`
- E02 样本：按品类级复核（见 path_check.md），无 gold 边可 MATCH

### t_018
- query：键盘外包装破损，签收 6 天，能退换吗？（订单号 O20261128018）
- gold_path：`[]（E02 样本，标注未给 product_id）`
- E02 样本：按品类级复核（见 path_check.md），无 gold 边可 MATCH

### t_019
- query：米袋外包装有污渍，签收 1 天，能退换吗？（订单号 O20261130019）
- gold_path：`[]（E02 样本，标注未给 product_id）`
- E02 样本：按品类级复核（见 path_check.md），无 gold 边可 MATCH

### t_020
- query：车厘子盒子压破了，果品有破损，签收 2 天，能退换吗？（订单号 O20261129020）
- gold_path：`[]（E02 样本，标注未给 product_id）`
- E02 样本：按品类级复核（见 path_check.md），无 gold 边可 MATCH

## 2. 失败样本：订单层 Cypher（不匹配侧，当前真实缺陷）

tasks.json 引用的订单号在 Order 节点中不存在 → C/E 按订单号查 order_info 时 E03/留空。

- **t_001** `O20261129001` → 不匹配（订单不存在）
- **t_002** `O20261130002` → 不匹配（订单不存在）
- **t_003** `O20261128003` → 不匹配（订单不存在）
- **t_004** `O20261125004` → 不匹配（订单不存在）
- **t_005** `O20261130005` → 不匹配（订单不存在）
- **t_006** `O20261128006` → 不匹配（天数冲突：图 1 天 vs 题面 7 天）
- **t_007** `O20261203007` → 不匹配（订单不存在）
- **t_008** `O20261124008` → 不匹配（订单不存在）
- **t_009** `O20261120009` → 不匹配（订单不存在）
- **t_010** `O20261120010` → 不匹配（订单不存在）
- **t_011** `O20261126011` → 不匹配（订单不存在）
- **t_012** `O20261122012` → 不匹配（订单不存在）
- **t_013** `O20261201013` → 不匹配（订单不存在）
- **t_014** `O20261130014` → 不匹配（订单不存在）
- **t_015** `O20261126015` → 不匹配（订单不存在）
- **t_016** `O20261202016` → 不匹配（订单不存在）
- **t_017** `O20261201017` → 不匹配（订单不存在）
- **t_018** `O20261128018` → 不匹配（订单不存在）
- **t_019** `O20261130019` → 不匹配（订单不存在）
- **t_020** `O20261129020` → 不匹配（订单不存在）

## 3. 历史失败案例重放（w2 首轮 9/20 的真实断点，只读 MATCH）

以下旧 ID 来自第 1 周 seed 与标注的两套目录冲突（已按 D2-1 对齐修复）；
在现库重放旧查询，演示"不匹配"输出与断点定位方式。

### 品类命名不一致
```cypher
MATCH (c:Category {category_id: $cid}) RETURN c.category_id AS id, c.name AS name
```
- 参数：`{"cid": "C_CLOTHING"}`
- 返回：0 行 → **不匹配**
- 说明：旧 seed 用 C_CLOTHING，标注为 C_APPAREL → 0 行；现库标准 ID 为 C_APPAREL

### standard_id 后缀不一致
```cypher
MATCH (s:Standard {standard_id: $sid}) RETURN s.standard_id AS id
```
- 参数：`{"sid": "S_R1_package"}`
- 返回：0 行 → **不匹配**
- 说明：旧 slug 为 package，标注为 S_R1_pkg → 0 行

### 商品-品类映射不一致
```cypher
MATCH (p:Product {product_id: $pid})-[:BelongsTo]->(c:Category {category_id: $cid}) RETURN p.product_id AS pid, c.category_id AS cid
```
- 参数：`{"pid": "P003", "cid": "C_DIGITAL"}`
- 返回：0 行 → **不匹配**
- 说明：旧 seed P003=笔记本（数码），标注 P003=空调（家电）→ 0 行

### 商品不存在（E02 正确空结果）
```cypher
MATCH (p:Product {product_id: $pid}) RETURN p
```
- 参数：`{"pid": "P999"}`
- 返回：0 行 → **不匹配**
- 说明：不存在商品返回 0 行，不抛异常；节点层转 E02

### 对照组：现行标准 ID 同查询全部匹配

- `C_APPAREL` → 1 行 **匹配** `[{"id": "C_APPAREL", "name": "服饰鞋包"}]`
- `S_R1_pkg` → 1 行 **匹配** `[{"id": "S_R1_pkg"}]`
- `P003→C_APPLIANCE` → 1 行 **匹配** `[{"pid": "P003", "cid": "C_APPLIANCE"}]`