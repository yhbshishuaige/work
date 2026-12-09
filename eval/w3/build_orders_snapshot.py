#!/usr/bin/env python3
"""w3 修复：按"以标注为准"生成对齐 tasks.json 的订单快照 orders.csv（20 笔）。

口径（与组长确认的方向一致）：
- 订单号、商品、签收天数全部取自 tasks.json 题面（gold_path 的 Product + query 解析天数）；
- 题面未写天数的样本（t_002/t_005）按窗口内处理，signed_days 缺省取 3（与
  path_check/retrieval 的"未写明按窗口内"口径一致，不影响 gold_hops=4）；
- signed_date = 参考日 2026-11-28 - 题面签收天数（t_006 = 2026-11-21 → 正好第 7 天）；
- pay_time = signed_date - 4 天 T10:00:00+08:00（保证支付早于签收，含时区）；
- buyer_id = U1001..U1020，status = 已签收；
- E02 样本（t_017~t_020，gold_path=[]）标注未给 product_id，按题面商品名在
  对应品类（C_DIGITAL / C_FRESH）内做保守映射，并在待确认清单里请 D 复核：
    t_017 耳机 → P007（C_DIGITAL）    t_018 键盘 → P008（C_DIGITAL）
    t_019 米袋 → P010（C_FRESH）      t_020 车厘子 → P009（C_FRESH）
  映射只影响 Order→Product 外键，四条样本均为 E02（品类无规则），不影响路径与结论。

生成后自动做静态一致性检查（20 行、订单号唯一、商品存在、日期合法）。
原 orders.csv 备份为 orders_w2_backup.csv（历史证据，不删除）。

用法：
    python3 eval/w3/build_orders_snapshot.py            # 写入 graph/seed/orders.csv
    python3 eval/w3/build_orders_snapshot.py --dry-run  # 只打印，不落盘
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED = ROOT / "graph" / "seed"
REFERENCE_DATE = date(2026, 11, 28)

# E02 样本的品类内商品映射（标注缺 product_id，待 D 复核；不影响 E02 结论）
E02_PRODUCT_MAP = {
    "t_017": "P007",  # 耳机充电仓（C_DIGITAL）
    "t_018": "P008",  # 键盘外包装（C_DIGITAL）
    "t_019": "P010",  # 米袋外包装（C_FRESH）
    "t_020": "P009",  # 车厘子盒子（C_FRESH）
}

CN_NUM = {"一": 1, "两": 2, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7,
          "八": 8, "九": 9, "十": 10}


def parse_days(query: str) -> int | None:
    m = re.search(r"(?:签收|第|已经|用了|收到)[^0-9一二两三四五六七八九十]{0,4}(\d+)\s*天", query or "")
    if m:
        return int(m.group(1))
    m = re.search(r"(?:签收|第|已经|用了|收到)[^0-9一二两三四五六七八九十]{0,4}([一二两三四五六七八九十])\s*天", query or "")
    return CN_NUM.get(m.group(1)) if m else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    tasks = json.loads((ROOT / "eval" / "input" / "tasks.json").read_text(encoding="utf-8"))
    products = {r["product_id"] for r in csv.DictReader((SEED / "products.csv").open(encoding="utf-8"))}

    rows = []
    problems = []
    for i, t in enumerate(tasks, start=1):
        tid = t["task_id"]
        m = re.search(r"O\d+", t["query"])
        oid = m.group(0) if m else None
        days = parse_days(t["query"])
        if days is None:
            days = 3  # 题面未写天数：按窗口内缺省（t_002/t_005，gold_hops=4）
        pid = next((n.split(":", 1)[1] for n in t["gold_path"] if n.startswith("Product:")), None)
        if pid is None:
            pid = E02_PRODUCT_MAP.get(tid)
        if not oid or days is None or pid not in products:
            problems.append(f"{tid}: order_id={oid} days={days} product={pid} 解析失败")
            continue
        signed = REFERENCE_DATE - timedelta(days=days)
        pay = signed - timedelta(days=4)
        rows.append({
            "order_id": oid, "product_id": pid,
            "signed_date": signed.isoformat(),
            "pay_time": f"{pay.isoformat()}T10:00:00+08:00",
            "buyer_id": f"U{1000 + i}", "status": "已签收",
        })

    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    if len(rows) != 20 or len({r["order_id"] for r in rows}) != 20:
        print("行数或订单号唯一性不满足 20", file=sys.stderr)
        return 1

    header = ["order_id", "product_id", "signed_date", "pay_time", "buyer_id", "status"]
    print(f"{'order_id':<14} {'product':<8} {'signed_date':<12} days  task")
    for r, t in zip(rows, tasks):
        days = (REFERENCE_DATE - date.fromisoformat(r["signed_date"])).days
        print(f"{r['order_id']:<14} {r['product_id']:<8} {r['signed_date']:<12} {days:>4}  {t['task_id']}")

    if args.dry_run:
        print("\n[dry-run] 未写盘")
        return 0

    target = SEED / "orders.csv"
    backup = SEED / "orders_w2_backup.csv"
    if target.is_file() and not backup.is_file():
        backup.write_bytes(target.read_bytes())
        print(f"\n原 orders.csv 已备份：{backup}")
    with target.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=header, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"已写入：{target}（20 笔，对齐 tasks.json）")
    return 0


if __name__ == "__main__":
    sys.exit(main())