#!/usr/bin/env python3
"""w3 订单快照预检（只读）：tasks.json 引用的订单号在 Neo4j Order 节点中的存在性。

对应 C 预检 order_ready 与 E 自查表点名的订单缺口，A 侧独立复核并留档。
不改任何数据；签收天数按演示参考日 2026-11-28 计算，并与题面解析天数对比。

用法：
    python3 eval/w3/order_precheck.py --out eval/before/order_precheck.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "graph"))
from retrieval import load_env, _open_driver  # noqa: E402

REFERENCE_DATE = date(2026, 11, 28)  # 与 check_seed.py / C smoke 用例一致


def parse_days(query: str) -> int | None:
    # 题面数字写法含中文数字（"三天"/"两天"），一并解析
    cn = {"一": 1, "两": 2, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7,
          "八": 8, "九": 9, "十": 10}
    m = re.search(r"(?:签收|第|已经|用了|收到)[^0-9一二两三四五六七八九十]{0,4}(\d+)\s*天", query or "")
    if m:
        return int(m.group(1))
    m = re.search(r"(?:签收|第|已经|用了|收到)[^0-9一二两三四五六七八九十]{0,4}([一二两三四五六七八九十])\s*天", query or "")
    return cn.get(m.group(1)) if m else None


def main() -> int:
    ap = argparse.ArgumentParser(description="tasks.json 订单号在图谱中的存在性预检（只读）")
    ap.add_argument("--tasks", default=str(ROOT / "eval" / "input" / "tasks.json"))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    tasks = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
    env = load_env(ROOT / ".env")
    driver = _open_driver(env)
    rows = []
    try:
        with driver.session(database=env["NEO4J_DATABASE"]) as s:
            for t in tasks:
                m = re.search(r"O\d+", t["query"])
                oid = m.group(0) if m else None
                rec = list(s.run(
                    "MATCH (o:Order {order_id: $oid})-[:RefersTo]->(p:Product) "
                    "RETURN o.signed_date AS sd, p.product_id AS pid", oid=oid))
                sd = rec[0]["sd"] if rec else None
                rows.append({
                    "task_id": t["task_id"],
                    "order_id": oid,
                    "exists_in_graph": bool(rec),
                    "signed_date": sd,
                    "signed_days_at_ref": (REFERENCE_DATE - date.fromisoformat(sd)).days if sd else None,
                    "days_from_query": parse_days(t["query"]),
                    "product_id_in_graph": rec[0]["pid"] if rec else None,
                    "gold_product": next((n.split(":", 1)[1] for n in t["gold_path"]
                                          if n.startswith("Product:")), None),
                })
    finally:
        driver.close()

    ready = sum(1 for r in rows if r["exists_in_graph"])
    conflicts = [r["task_id"] for r in rows
                 if r["exists_in_graph"] and r["days_from_query"] is not None
                 and r["signed_days_at_ref"] != r["days_from_query"]]
    payload = {
        "reference_date": str(REFERENCE_DATE),
        "order_ready": f"{ready}/{len(rows)}",
        "missing_tasks": [r["task_id"] for r in rows if not r["exists_in_graph"]],
        "day_conflicts": conflicts,
        "rows": rows,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"order_ready: {payload['order_ready']}")
    print(f"missing ({len(payload['missing_tasks'])}): {', '.join(payload['missing_tasks'])}")
    print(f"day_conflicts: {conflicts}")
    print(f"已生成：{out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())