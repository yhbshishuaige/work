#!/usr/bin/env python3
"""w3 交付①：失败样本 Cypher 查询执行结果（路径匹配 / 不匹配对照）。

三组证据（全部在真实 Neo4j 上执行，逐条记录 Cypher 原文、参数、返回行）：
1) 20 条标注样本逐段 MATCH：gold_path 每条边是否存在（匹配），并跑 q_rule_1/2/3
   与实跑 retrieve 对比（当前 seed 下 20/20 匹配，作为"匹配"侧全量证据）；
2) 失败样本订单层 Cypher：tasks.json 订单号在 Order 节点的存在性（不匹配侧，
   19 缺失 + t_006 天数冲突）；
3) 历史失败案例重放（w2 首轮 9/20 的三类真实断点，用旧 ID 做只读 MATCH，
   演示"不匹配"输出与断点定位）：C_CLOTHING、S_R1_package、P003→C_DIGITAL。

用法：
    python3 eval/w3/cypher_evidence.py --out-dir eval/before
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "graph"))
sys.path.insert(0, str(ROOT / "eval"))
from retrieval import load_env, _open_driver, retrieve  # noqa: E402
from path_check import parse_signed_days, EXPECTED_RELS, split_node  # noqa: E402

REFERENCE_DATE = date(2026, 11, 28)


def run_q(session, cypher: str, **params) -> list[dict]:
    return [r.data() for r in session.run(cypher, **params)]


def edge_match(session, path: list[str]) -> list[dict]:
    """逐段 MATCH gold_path 的边（4 跳第 4 段真实边是 Rule→Standard）。"""
    out = []
    rels = EXPECTED_RELS.get(len(path) - 1) or []
    for i, (left, right) in enumerate(zip(path, path[1:])):
        ll, lid = split_node(left)
        rl, rid = split_node(right)
        rel = rels[i]
        sl, sid = (ll, lid)
        if rel == "HasStandard":
            rule = next(n for n in path if n.startswith("Rule:"))
            sl, sid = split_node(rule)
        cypher = (f"MATCH (a:`{sl}` {{{sl.lower()}_id: $lid}})"
                  f"-[:`{rel}`]->(b:`{rl}` {{{rl.lower()}_id: $rid}}) "
                  "RETURN a, b")
        rows = run_q(session, cypher, lid=sid, rid=rid)
        out.append({"edge": f"{sl}:{sid} -[{rel}]-> {rl}:{rid}",
                    "cypher": cypher, "params": {"lid": sid, "rid": rid},
                    "rows": len(rows), "match": bool(rows)})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    tasks = json.loads((ROOT / "eval" / "input" / "tasks.json").read_text(encoding="utf-8"))
    env = load_env(ROOT / ".env")
    driver = _open_driver(env)
    md = [f"# 失败样本 Cypher 查询执行证据（路径匹配 / 不匹配）",
          f"",
          f"> 生成：{datetime.now():%Y-%m-%d %H:%M:%S}　|　脚本：`eval/w3/cypher_evidence.py`",
          f"> 实例：`{env['NEO4J_URI']}`（本机 neo4j-zmt 容器）",
          f"> 参考日：{REFERENCE_DATE}；tasks.json 只读，sha256 前 16 位见 path_check.json",
          ""]
    payload = {"generated": datetime.now().isoformat(), "uri": env["NEO4J_URI"],
               "tasks": [], "order_failures": [], "historical_mismatch": []}
    try:
        with driver.session(database=env["NEO4J_DATABASE"]) as s:
            md += ["## 1. 20 条标注样本逐边 MATCH（匹配侧全量证据）", ""]
            for t in tasks:
                tid = t["task_id"]
                gold = t.get("gold_path") or []
                rec = {"task_id": tid, "gold_path": gold, "edges": [], "retrieve": None}
                md += [f"### {tid}", f"- query：{t['query']}",
                       f"- gold_path：`{' → '.join(gold) or '[]（E02 样本，标注未给 product_id）'}`"]
                if gold:
                    rec["edges"] = edge_match(s, gold)
                    for e in rec["edges"]:
                        md.append(f"- `{e['edge']}` → **{'匹配' if e['match'] else '不匹配'}**（{e['rows']} 行）")
                    pid = next(split_node(n)[1] for n in gold if n.startswith("Product:"))
                    dt = (t.get("gold_conditions") or {}).get("damage_type")
                    days = parse_signed_days(t["query"])
                    res = retrieve(product_id=pid, damage_types=[dt] if dt else None,
                                   signed_days=days, session=s)
                    rec["retrieve"] = res
                    match = res["path_nodes"] == gold
                    md.append(f"- retrieve(product_id={pid}, damage_type={dt}, signed_days={days})："
                              f"hops={res['hops']} error={res['error']} → 与 gold **{'一致' if match else '不一致'}**")
                    md.append(f"  - 实跑 path：`{' → '.join(res['path_nodes']) or '[]'}`")
                else:
                    md.append("- E02 样本：按品类级复核（见 path_check.md），无 gold 边可 MATCH")
                md.append("")
                payload["tasks"].append(rec)

            md += ["## 2. 失败样本：订单层 Cypher（不匹配侧，当前真实缺陷）", "",
                   "tasks.json 引用的订单号在 Order 节点中不存在 → C/E 按订单号查 order_info 时 E03/留空。", ""]
            for t in tasks:
                import re
                m = re.search(r"O\d+", t["query"])
                oid = m.group(0) if m else None
                cypher = ("MATCH (o:Order {order_id: $oid})-[:RefersTo]->(p:Product) "
                          "RETURN o.order_id AS order_id, o.signed_date AS signed_date, p.product_id AS product_id")
                rows = run_q(s, cypher, oid=oid)
                days_graph = (REFERENCE_DATE - date.fromisoformat(rows[0]["signed_date"])).days if rows else None
                days_query = parse_signed_days(t["query"])
                status = "匹配" if rows else "不匹配（订单不存在）"
                if rows and days_query is not None and days_graph != days_query:
                    status = f"不匹配（天数冲突：图 {days_graph} 天 vs 题面 {days_query} 天）"
                rec = {"task_id": t["task_id"], "order_id": oid, "cypher": cypher,
                       "rows": rows, "days_graph": days_graph, "days_query": days_query, "status": status}
                payload["order_failures"].append(rec)
                md.append(f"- **{t['task_id']}** `{oid}` → {status}")
            md.append("")

            md += ["## 3. 历史失败案例重放（w2 首轮 9/20 的真实断点，只读 MATCH）", "",
                   "以下旧 ID 来自第 1 周 seed 与标注的两套目录冲突（已按 D2-1 对齐修复）；",
                   "在现库重放旧查询，演示\"不匹配\"输出与断点定位方式。", ""]
            hist = [
                ("品类命名不一致", "MATCH (c:Category {category_id: $cid}) RETURN c.category_id AS id, c.name AS name",
                 {"cid": "C_CLOTHING"}, "旧 seed 用 C_CLOTHING，标注为 C_APPAREL → 0 行；现库标准 ID 为 C_APPAREL"),
                ("standard_id 后缀不一致", "MATCH (s:Standard {standard_id: $sid}) RETURN s.standard_id AS id",
                 {"sid": "S_R1_package"}, "旧 slug 为 package，标注为 S_R1_pkg → 0 行"),
                ("商品-品类映射不一致", "MATCH (p:Product {product_id: $pid})-[:BelongsTo]->(c:Category {category_id: $cid}) RETURN p.product_id AS pid, c.category_id AS cid",
                 {"pid": "P003", "cid": "C_DIGITAL"}, "旧 seed P003=笔记本（数码），标注 P003=空调（家电）→ 0 行"),
                ("商品不存在（E02 正确空结果）", "MATCH (p:Product {product_id: $pid}) RETURN p",
                 {"pid": "P999"}, "不存在商品返回 0 行，不抛异常；节点层转 E02"),
            ]
            for name, cypher, params, note in hist:
                rows = run_q(s, cypher, **params)
                rec = {"case": name, "cypher": cypher, "params": params, "rows": rows, "note": note}
                payload["historical_mismatch"].append(rec)
                md += [f"### {name}", "```cypher", cypher, "```",
                       f"- 参数：`{json.dumps(params, ensure_ascii=False)}`",
                       f"- 返回：{len(rows)} 行 → **{'匹配' if rows else '不匹配'}**",
                       f"- 说明：{note}", ""]
            # 对照：同查询换成现行标准 ID → 匹配
            md += ["### 对照组：现行标准 ID 同查询全部匹配", ""]
            for name, cypher, params in [
                ("C_APPAREL", "MATCH (c:Category {category_id: $cid}) RETURN c.category_id AS id, c.name AS name", {"cid": "C_APPAREL"}),
                ("S_R1_pkg", "MATCH (s:Standard {standard_id: $sid}) RETURN s.standard_id AS id", {"sid": "S_R1_pkg"}),
                ("P003→C_APPLIANCE", "MATCH (p:Product {product_id: $pid})-[:BelongsTo]->(c:Category {category_id: $cid}) RETURN p.product_id AS pid, c.category_id AS cid", {"pid": "P003", "cid": "C_APPLIANCE"}),
            ]:
                rows = run_q(s, cypher, **params)
                md.append(f"- `{name}` → {len(rows)} 行 **{'匹配' if rows else '不匹配'}** `{json.dumps(rows, ensure_ascii=False)}`")
    finally:
        driver.close()

    (out_dir / "cypher_evidence.md").write_text("\n".join(md), encoding="utf-8")
    (out_dir / "cypher_evidence.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    n_edge = sum(len(r["edges"]) for r in payload["tasks"])
    n_match = sum(1 for r in payload["tasks"] for e in r["edges"] if e["match"])
    n_order_ok = sum(1 for r in payload["order_failures"] if r["rows"])
    print(f"逐边 MATCH：{n_match}/{n_edge} 匹配")
    print(f"订单层：{n_order_ok}/20 存在")
    print(f"已生成：{out_dir/'cypher_evidence.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())