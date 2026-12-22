#!/usr/bin/env python3
"""w4 七簇场景扩充验收：7 条规则簇完整链路 + 原查询回归 + 边界复测。

检查内容（全部在真实 Neo4j 上执行，结果落 md/json）：
1) 种子规模：9 Category / 18 Product / 7 Rule / 7 Window / 17 Standard / 28 Order → 86 节点 / 77 关系；
2) 七簇完整链路：R1–R7 每条规则都有 品类→规则→窗口 + ≥1 标准 + ≥1 商品；
   代表商品用 retrieve() 实跑得到 4 跳完整路径（Product→Category→Rule→Window→Standard）；
3) 查询语句回归（q_rule_1/2/3 + q_window + q_evidence）：
   - q_rule_1：18 个商品逐个跑，14 个有规则商品 3 跳、P007–P010 仍返回 0 行（E02 不变）；
   - q_rule_2：7 条规则 × 17 条标准 = 17 组覆盖组合全部 4 跳且标准节点一致；未覆盖类型返回 0 行；
   - q_rule_3：7 条规则 × 全标准展开，行数 = 该规则标准数且全 4 跳；
   - q_window / q_evidence：7 条规则窗口天数、outside_window_decision 与种子一致；
4) 不变量：节点数 = hops + 1、len(path_rels) = hops、rule_ids 升序；
5) 7 簇窗口边界：每条规则代表商品在“第 N 天=窗口内 4 跳、第 N+1 天=窗口外 3 跳”14/14；
6) E02 保持：P007–P010 仍为 hops=0 + error=E02（w3 四条 E02 样本不受新增规则影响）。

用法：
    python3 eval/w4/cluster_check.py --out-dir eval/w4
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "graph"))
from retrieval import load_env, _open_driver, _read_query, retrieve, validate_path  # noqa: E402

SEED = ROOT / "graph" / "seed"
EXPECTED_NODES = {"Product": 18, "Category": 9, "Rule": 7, "Window": 7, "Standard": 17, "Order": 28}
EXPECTED_RULES = [f"R{i}" for i in range(1, 8)]
E02_PRODUCTS = ["P007", "P008", "P009", "P010"]


def read_csv(name: str) -> list[dict[str, str]]:
    with (SEED / name).open(encoding="utf-8", newline="") as handle:
        return [{(k or "").strip(): (v or "").strip() for k, v in row.items() if k} for row in csv.DictReader(handle)]


def run_rows(session, query: str, **params) -> list[dict]:
    return [record.data() for record in session.run(query, **params)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="w4 七簇完整链路与查询回归检查")
    parser.add_argument("--out-dir", default=str(ROOT / "eval" / "w4"), help="输出目录")
    parser.add_argument("--env-file", default=str(ROOT / ".env"))
    args = parser.parse_args(argv)

    tables = {name: read_csv(name) for name in (
        "categories.csv", "products.csv", "rules.csv", "windows.csv", "standards.csv", "orders.csv")}
    env = load_env(Path(args.env_file))
    driver = _open_driver(env)
    checks: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append((name, ok, detail))

    clusters: list[dict] = []
    boundary_rows: list[dict] = []
    query_rows: list[dict] = []
    try:
        with driver.session(database=env["NEO4J_DATABASE"]) as session:
            # 1) 规模
            counts = {
                label: session.run(f"MATCH (n:`{label}`) RETURN count(n) AS c").single()["c"]
                for label in EXPECTED_NODES
            }
            rel_counts = {
                rel: session.run(f"MATCH ()-[r:`{rel}`]->() RETURN count(r) AS c").single()["c"]
                for rel in ("BelongsTo", "AppliesTo", "HasWindow", "HasStandard", "RefersTo")
            }
            total_nodes = sum(counts.values())
            total_rels = sum(rel_counts.values())
            for label, expected in EXPECTED_NODES.items():
                add(f"节点 {label} = {expected}", counts[label] == expected, f"实际 {counts[label]}")
            add("节点合计 = 86", total_nodes == 86, f"实际 {total_nodes} {counts}")
            add("关系合计 = 77", total_rels == 77, f"实际 {total_rels} {rel_counts}")
            add("孤立节点 = 0", session.run(
                "MATCH (n) WHERE any(l IN labels(n) WHERE l IN $labels) AND NOT (n)--() RETURN count(n) AS c",
                labels=list(EXPECTED_NODES)).single()["c"] == 0)

            # 2) 七簇完整链路
            rule_ids = sorted(row["rule_id"] for row in tables["rules.csv"])
            add("规则为 R1–R7 共 7 条", rule_ids == EXPECTED_RULES, f"实际 {rule_ids}")
            rule_meta = {row["rule_id"]: row for row in tables["rules.csv"]}
            windows = {row["rule_id"]: int(row["days"]) for row in tables["windows.csv"]}
            standards_by_rule: dict[str, list[dict]] = {}
            for row in tables["standards.csv"]:
                standards_by_rule.setdefault(row["rule_id"], []).append(row)

            for rule_id in EXPECTED_RULES:
                meta = rule_meta[rule_id]
                cat_rows = run_rows(
                    session,
                    "MATCH (c:Category)-[:AppliesTo]->(r:Rule {rule_id: $rule_id}) "
                    "RETURN c.category_id AS category_id, c.name AS category_name ORDER BY c.category_id",
                    rule_id=rule_id,
                )
                products = run_rows(
                    session,
                    "MATCH (p:Product)-[:BelongsTo]->(c:Category)-[:AppliesTo]->(r:Rule {rule_id: $rule_id}) "
                    "RETURN p.product_id AS product_id, p.name AS name ORDER BY p.product_id",
                    rule_id=rule_id,
                )
                std_rows = run_rows(
                    session,
                    "MATCH (r:Rule {rule_id: $rule_id})-[:HasStandard]->(s:Standard) "
                    "RETURN s.standard_id AS standard_id, s.damage_type AS damage_type, "
                    "s.is_non_human AS is_non_human, s.threshold AS threshold ORDER BY s.damage_type",
                    rule_id=rule_id,
                )
                window_rows = run_rows(session, _read_query("q_window.cypher"), rule_id=rule_id)
                window = window_rows[0] if window_rows else None
                complete = len(cat_rows) == 1 and len(products) >= 1 and len(std_rows) >= 1 and window is not None
                rep = None
                rep_result = None
                if complete:
                    rep = products[0]
                    rep_damage = std_rows[0]["damage_type"]
                    rep_result = retrieve(
                        product_id=rep["product_id"], damage_types=[rep_damage], signed_days=2, session=session)
                    complete = (
                        rep_result["hops"] == 4
                        and rep_result["rule_ids"] == [rule_id]
                        and rep_result["error"] is None
                        and validate_path(rep_result)
                        and rep_result["rule_evidence"] is not None
                        and rep_result["rule_evidence"]["standard_id"] == std_rows[0]["standard_id"]
                    )
                add(
                    f"簇 {rule_id} 完整链路（商品→品类→规则→窗口→标准）",
                    complete,
                    f"品类={cat_rows[0]['category_id'] if cat_rows else '-'} "
                    f"商品={[p['product_id'] for p in products]} 标准={len(std_rows)} "
                    f"窗口={window['days'] if window else '-'}天 "
                    f"代表路径={rep_result['path_nodes'] if rep_result else '-'}",
                )
                clusters.append({
                    "rule_id": rule_id,
                    "rule_name": meta["rule_name"],
                    "category_id": cat_rows[0]["category_id"] if cat_rows else None,
                    "category_name": cat_rows[0]["category_name"] if cat_rows else None,
                    "decision": meta["decision"],
                    "outside_window_decision": window["outside_window_decision"] if window else None,
                    "window_days": int(window["days"]) if window else None,
                    "products": products,
                    "standards": std_rows,
                    "representative": {
                        "product_id": rep["product_id"] if rep else None,
                        "product_name": rep["name"] if rep else None,
                        "damage_type": std_rows[0]["damage_type"] if std_rows else None,
                        "path_nodes": rep_result["path_nodes"] if rep_result else [],
                        "path_rels": rep_result["path_rels"] if rep_result else [],
                        "hops": rep_result["hops"] if rep_result else 0,
                        "rule_evidence": rep_result["rule_evidence"] if rep_result else None,
                    },
                })

            # 3) 查询回归
            q1 = _read_query("q_rule_1.cypher")
            q2 = _read_query("q_rule_2.cypher")
            q3 = _read_query("q_rule_3.cypher")
            qw = _read_query("q_window.cypher")
            qe = _read_query("q_evidence.cypher")

            product_ids = [row["product_id"] for row in tables["products.csv"]]
            q1_with_rule = 0
            q1_ok = True
            q1_detail = []
            for pid in product_ids:
                rows = run_rows(session, q1, product_id=pid)
                if pid in E02_PRODUCTS:
                    if rows:
                        q1_ok = False
                        q1_detail.append(f"{pid} 期望 E02 却返回 {len(rows)} 行")
                else:
                    if len(rows) != 1 or not validate_path(rows[0]) or rows[0]["hops"] != 3:
                        q1_ok = False
                        q1_detail.append(f"{pid} 返回 {len(rows)} 行/hops={rows[0].get('hops') if rows else '-'}")
                    else:
                        q1_with_rule += 1
            add(
                "q_rule_1 回归：14 个有规则商品 3 跳 / 4 个 E02 商品 0 行",
                q1_ok and q1_with_rule == 14,
                f"有规则 {q1_with_rule}/14，E02 0 行；{'；'.join(q1_detail)}" if q1_detail else f"有规则 {q1_with_rule}/14",
            )

            q2_ok = True
            q2_checked = 0
            q2_detail = []
            for cluster in clusters:
                rule_id = cluster["rule_id"]
                pid = cluster["products"][0]["product_id"]
                for std in cluster["standards"]:
                    rows = run_rows(session, q2, product_id=pid, damage_type=std["damage_type"])
                    if (len(rows) != 1 or not validate_path(rows[0]) or rows[0]["hops"] != 4
                            or rows[0]["path_nodes"][-1] != f"Standard:{std['standard_id']}"
                            or rows[0]["rule_ids"] != [rule_id]):
                        q2_ok = False
                        q2_detail.append(f"{pid}/{std['damage_type']} 异常 rows={len(rows)}")
                    q2_checked += 1
                    query_rows.append({
                        "query": "q_rule_2", "params": {"product_id": pid, "damage_type": std["damage_type"]},
                        "rows": len(rows), "hops": rows[0]["hops"] if rows else None,
                        "path_nodes": rows[0]["path_nodes"] if rows else [],
                    })
                # 每个 E02 商品在所有 5 类下都应 E02
            for pid in E02_PRODUCTS:
                for damage in ("裂痕", "污渍", "缺件", "包装破损", "无明显破损"):
                    res = retrieve(product_id=pid, damage_types=[damage], session=session)
                    if not (res["error"] == "E02" and res["hops"] == 0 and res["path_nodes"] == []):
                        q2_ok = False
                        q2_detail.append(f"{pid}/{damage} 不是 E02：{res}")
            add(
                "q_rule_2 回归：7 规则 × 17 标准 = 17 组 4 跳且标准一致；E02 商品仍空路径",
                q2_ok and q2_checked == 17,
                f"覆盖组合 {q2_checked}/17；{'；'.join(q2_detail)}" if q2_detail else f"覆盖组合 {q2_checked}/17 + E02 4×5 全通过",
            )

            q3_ok = True
            q3_detail = []
            for cluster in clusters:
                rid = cluster["rule_id"]
                pid = cluster["products"][0]["product_id"]
                rows = run_rows(session, q3, product_id=pid, damage_type=None)
                expected_n = len(cluster["standards"])
                if (len(rows) != expected_n or any(r["hops"] != 4 or not validate_path(r) for r in rows)
                        or any(r["rule_ids"] != [rid] for r in rows)):
                    q3_ok = False
                    q3_detail.append(f"{rid} 期望 {expected_n} 行，实际 {len(rows)} 行")
            add("q_rule_3 回归：7 簇全标准展开行数与标准数一致且均为 4 跳", q3_ok,
                "；".join(q3_detail) or "17 条标准全部覆盖")

            qw_ok = True
            qw_detail = []
            qe_ok = True
            qe_detail = []
            for cluster in clusters:
                rid = cluster["rule_id"]
                pid = cluster["products"][0]["product_id"]
                wrows = run_rows(session, qw, rule_id=rid)
                expected_window = windows[rid]
                if (len(wrows) != 1 or wrows[0]["days"] != expected_window
                        or wrows[0]["outside_window_decision"] != rule_meta[rid]["outside_window_decision"]
                        or wrows[0]["window_id"] != f"W_{rid}"):
                    qw_ok = False
                    qw_detail.append(f"{rid} 异常 {wrows}")
                for std in cluster["standards"]:
                    erows = run_rows(session, qe, rule_id=rid, damage_type=std["damage_type"])
                    if (len(erows) != 1 or erows[0]["standard_id"] != std["standard_id"]
                            or bool(erows[0]["is_non_human"]) != bool(std["is_non_human"])
                            or erows[0]["threshold"] != std["threshold"]
                            or erows[0]["damage_type"] != std["damage_type"]):
                        qe_ok = False
                        qe_detail.append(f"{rid}/{std['damage_type']} 异常 {erows}")
            add("q_window 回归：7 条规则窗口天数与 outside_window_decision 来自图谱字段", qw_ok,
                "；".join(qw_detail) or "W_R1–W_R7 与种子一致")
            add("q_evidence 回归：17 条标准四子字段与种子一致", qe_ok,
                "；".join(qe_detail) or "17/17 一致")

            # 4) 7 簇边界：第 N 天 4 跳 / 第 N+1 天 3 跳
            boundary_ok = True
            boundary_detail = []
            for cluster in clusters:
                rid = cluster["rule_id"]
                pid = cluster["products"][0]["product_id"]
                damage = cluster["standards"][0]["damage_type"]
                days = windows[rid]
                for offset, exp_hops, exp_ev in ((0, 4, True), (1, 3, False)):
                    signed = days + offset
                    res = retrieve(product_id=pid, damage_types=[damage], signed_days=signed, session=session)
                    ok = (res["hops"] == exp_hops and (res["rule_evidence"] is not None) == exp_ev
                          and res["error"] is None and res["rule_ids"] == [rid])
                    boundary_ok = boundary_ok and ok
                    if not ok:
                        boundary_detail.append(f"{rid}/{pid}/{damage} signed={signed} 期望 hops={exp_hops} 实际 {res['hops']}")
                    boundary_rows.append({
                        "rule_id": rid, "product_id": pid, "damage_type": damage,
                        "window_days": days, "signed_days": signed,
                        "expected_hops": exp_hops, "actual_hops": res["hops"],
                        "expected_evidence": exp_ev, "actual_evidence": res["rule_evidence"] is not None,
                        "outside_window_decision": cluster["outside_window_decision"],
                        "ok": ok,
                    })
            add("7 簇窗口边界 14/14：第 N 天 4 跳、第 N+1 天 3 跳（含边界）", boundary_ok,
                "；".join(boundary_detail) or "R1–R7 每条规则 2 例全部 PASS")

            # 5) 原 E02 4 商品保持
            e02_ok = all(
                retrieve(product_id=pid, damage_types=["裂痕"], session=session)["error"] == "E02"
                for pid in E02_PRODUCTS
            )
            add("E02 保持：P007–P010 仍返回空路径 + error=E02", e02_ok, "4/4 保持 E02")
    finally:
        driver.close()

    failed = [name for name, ok, _ in checks if not ok]
    generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated": generated,
        "scope": "w4_7clusters_verification",
        "summary": {"total": len(checks), "passed": len(checks) - len(failed), "failed": len(failed), "all_pass": not failed},
        "checks": [{"name": n, "ok": o, "detail": d} for n, o, d in checks],
        "clusters": clusters,
        "boundary_cases": boundary_rows,
        "query_samples": query_rows[:20],
    }
    (out_dir / "cluster_check.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [
        "# w4 七簇完整链路与查询回归（实测）",
        "",
        f"> 生成：{generated}　|　脚本：`eval/w4/cluster_check.py`　|　数据源：本机 Neo4j（w4 七簇 86/77）",
        "> 口径：在 w3 基础上追加 R4–R7 四簇，既有 P001–P010 / R1–R3 / 20 笔订单 / 4 条 E02 保持不动。",
        "",
        "## 1. 汇总",
        "",
        "| 项 | 值 |",
        "| --- | --- |",
        f"| 检查项 | {len(checks)} |",
        f"| 通过 | **{len(checks) - len(failed)}** |",
        f"| 失败 | **{len(failed)}** |",
        f"| 结论 | **{'PASS' if not failed else 'FAIL'}** |",
        "",
        "## 2. 七簇完整链路清单",
        "",
        "| 簇 | 规则 | 品类 | 商品 | 窗口 | 标准数 | 规则结论 | 代表 4 跳路径 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c in clusters:
        products = "、".join(p["product_id"] for p in c["products"])
        rep = c["representative"]
        path = " → ".join(rep["path_nodes"]) if rep["path_nodes"] else "—"
        md.append(
            f"| {c['rule_id']} | {c['rule_name']} | {c['category_id']} {c['category_name']} | {products} | "
            f"{c['window_days']} 天 | {len(c['standards'])} | {c['decision']}（窗口外 {c['outside_window_decision']}） | `{path}` |")
    md += [
        "",
        "## 3. 逐项检查",
        "",
        "| # | 检查项 | 结论 | 说明 |",
        "| --- | --- | --- | --- |",
    ]
    for i, (name, ok, detail) in enumerate(checks, start=1):
        detail = (detail or "—").replace("|", "\\|")
        md.append(f"| {i} | {name} | {'PASS' if ok else 'FAIL'} | {detail} |")
    md += [
        "",
        "## 4. 七簇边界复测（第 N 天含边界 / 第 N+1 天窗口外）",
        "",
        "| 簇 | 商品 | 破损类型 | 窗口 | 签收天数 | 期望 hops | 实测 hops | 证据 | outside_window_decision | 结论 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for b in boundary_rows:
        md.append(
            f"| {b['rule_id']} | {b['product_id']} | {b['damage_type']} | {b['window_days']} | {b['signed_days']} | "
            f"{b['expected_hops']} | {b['actual_hops']} | {'有' if b['actual_evidence'] else 'null'} | "
            f"{b['outside_window_decision']} | {'PASS' if b['ok'] else 'FAIL'} |")
    md += [
        "",
        "## 5. 复跑",
        "",
        "```bash",
        "python3 eval/w4/cluster_check.py --out-dir eval/w4",
        "```",
        "",
    ]
    (out_dir / "cluster_check.md").write_text("\n".join(md), encoding="utf-8")

    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  {detail}" if detail else ""))
    print("-" * 78)
    print(f"汇总：{len(checks) - len(failed)}/{len(checks)} 通过，{len(failed)} 失败 → {'PASS' if not failed else 'FAIL'}")
    print(f"已生成：{out_dir/'cluster_check.md'}\n         {out_dir/'cluster_check.json'}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
