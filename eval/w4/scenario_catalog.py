#!/usr/bin/env python3
"""w4 新增场景标注建议（A 侧给 B/D 对齐用，NOT Gold，不改 D 的 tasks.json）。

输出：
- eval/w4/w4_scenario_tasks_proposal.json：8 条新增场景建议（2 条/新增簇），字段与 D 的 tasks.json
  对齐（task_id / query / gold_answer / gold_path / gold_hops / gold_conditions），并附
  product_id / category_id / order_id / signed_days / damage_type / rule_id / rule_evidence /
  reason / image_name / scenario_facts，供郭永亮按场景补图、D 复核标注。
- docs/w4/scenario_catalog.md：七簇场景清单 + 8 条新增建议 + 判定依据（全部实跑自图谱字段）。

判定口径（契约 v1.2 / 判定优先级）：
1) error 非空 → 需人工；
2) signed_days > window.days → 取 Rule.outside_window_decision；
3) 窗口内且 rule_evidence 非空 → 取 Rule.decision；
4) 其余 → 需人工。
所有结论字段都来自 Neo4j 查询结果，不在本脚本硬编码业务结论。

用法：
    python3 eval/w4/scenario_catalog.py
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
from retrieval import load_env, _open_driver, _read_query, retrieve  # noqa: E402

SEED = ROOT / "graph" / "seed"
DEFAULT_JSON = ROOT / "eval" / "w4" / "w4_scenario_tasks_proposal.json"
DEFAULT_MD = ROOT / "docs" / "w4" / "scenario_catalog.md"

# 8 条新增建议：订单已写入 graph/seed/orders.csv（前 20 条不动）
SCENARIOS = [
    {
        "task_id": "w4_001", "order_id": "O20261221021", "product_id": "P011",
        "damage_type": "包装破损", "signed_days": 7, "image_name": "w4_001.png",
        "query": "美妆精华液外包装破损且商品未拆封，签收第 7 天，能退换吗？（订单号 O20261221021）",
        "scenario_facts": {"damage_type": "包装破损", "package_damaged": True, "sealed": True, "non_human": True},
        "note": "R4 美妆 7 天边界当天（第 7 天计窗口内），命中 S_R4_pkg，规则结论可退换",
    },
    {
        "task_id": "w4_002", "order_id": "O20261222022", "product_id": "P012",
        "damage_type": "裂痕", "signed_days": 9, "image_name": "w4_002.png",
        "query": "口红瓶身有裂痕，签收已经 9 天，能退换吗？（订单号 O20261222022）",
        "scenario_facts": {"damage_type": "裂痕", "bottle_cracked": True, "non_human": True},
        "note": "R4 超窗 9>7，3 跳只到窗口，结论取 outside_window_decision=不可退换",
    },
    {
        "task_id": "w4_003", "order_id": "O20261223023", "product_id": "P013",
        "damage_type": "裂痕", "signed_days": 15, "image_name": "w4_003.png",
        "query": "陶瓷保温杯杯身有裂痕，签收正好第 15 天，能退换吗？（订单号 O20261223023）",
        "scenario_facts": {"damage_type": "裂痕", "body_cracked": True, "non_human": True},
        "note": "R5 家居 15 天边界当天，命中 S_R5_crack，规则结论不可退换（仅补发）",
    },
    {
        "task_id": "w4_004", "order_id": "O20261224024", "product_id": "P014",
        "damage_type": "包装破损", "signed_days": 16, "image_name": "w4_004.png",
        "query": "玻璃冷水壶外包装破损，签收已经 16 天，能退换吗？（订单号 O20261224024）",
        "scenario_facts": {"damage_type": "包装破损", "package_damaged": True, "item_damaged": True},
        "note": "R5 超窗 16>15，3 跳到窗口，取 outside_window_decision=不可退换",
    },
    {
        "task_id": "w4_005", "order_id": "O20261225025", "product_id": "P015",
        "damage_type": "缺件", "signed_days": 8, "image_name": "w4_005.png",
        "query": "跑鞋随附配件缺失，签收 8 天，能退换吗？（订单号 O20261225025）",
        "scenario_facts": {"damage_type": "缺件", "accessory_missing": True, "non_human": True},
        "note": "R6 运动 15 天窗口内，命中 S_R6_missing，规则结论可退换",
    },
    {
        "task_id": "w4_006", "order_id": "O20261226026", "product_id": "P016",
        "damage_type": "裂痕", "signed_days": 16, "image_name": "w4_006.png",
        "query": "冲锋衣面料开裂，签收已经 16 天，能退换吗？（订单号 O20261226026）",
        "scenario_facts": {"damage_type": "裂痕", "fabric_cracked": True, "non_human": True},
        "note": "R6 超窗 16>15，3 跳到窗口，取 outside_window_decision=不可退换",
    },
    {
        "task_id": "w4_007", "order_id": "O20261227027", "product_id": "P017",
        "damage_type": "包装破损", "signed_days": 0, "image_name": "w4_007.png",
        "query": "自动喂食器外包装破损，刚签收当天，能退换吗？（订单号 O20261227027）",
        "scenario_facts": {"damage_type": "包装破损", "package_damaged": True, "non_human": True},
        "note": "R7 宠物 7 天窗口内，命中 S_R7_pkg，规则结论需人工（人工核验内容物）",
    },
    {
        "task_id": "w4_008", "order_id": "O20261228028", "product_id": "P018",
        "damage_type": "无明显破损", "signed_days": 8, "image_name": "w4_008.png",
        "query": "宠物航空箱无可见破损，签收已经 8 天，能退换吗？（订单号 O20261228028）",
        "scenario_facts": {"damage_type": "无明显破损", "no_visible_damage": True},
        "note": "R7 超窗 8>7；即使有无明显破损标准，也优先取 outside_window_decision=不可退换",
    },
]


def read_csv(name: str) -> list[dict[str, str]]:
    with (SEED / name).open(encoding="utf-8", newline="") as handle:
        return [{(k or "").strip(): (v or "").strip() for k, v in row.items() if k} for row in csv.DictReader(handle)]


def jsonable(value):
    if isinstance(value, dict):
        return {k: jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="w4 新增场景标注建议生成（A 侧，NOT Gold）")
    parser.add_argument("--json", default=str(DEFAULT_JSON))
    parser.add_argument("--md", default=str(DEFAULT_MD))
    parser.add_argument("--env-file", default=str(ROOT / ".env"))
    args = parser.parse_args(argv)

    products = {row["product_id"]: row for row in read_csv("products.csv")}
    orders = {row["order_id"]: row for row in read_csv("orders.csv")}
    rules = {row["category_id"]: row for row in read_csv("rules.csv")}
    windows = {row["rule_id"]: row for row in read_csv("windows.csv")}
    standards = read_csv("standards.csv")
    env = load_env(Path(args.env_file))
    driver = _open_driver(env)
    cases = []
    clusters = []
    try:
        with driver.session(database=env["NEO4J_DATABASE"]) as session:
            # 七簇清单（给 B 补图用）
            for rule in sorted(read_csv("rules.csv"), key=lambda r: r["rule_id"]):
                rid = rule["rule_id"]
                prods = [p for p in products.values() if p["category_id"] == rule["category_id"]]
                stds = [s for s in standards if s["rule_id"] == rid]
                clusters.append({
                    "rule_id": rid,
                    "rule_name": rule["rule_name"],
                    "category_id": rule["category_id"],
                    "decision": rule["decision"],
                    "outside_window_decision": rule["outside_window_decision"],
                    "window_days": int(windows[rid]["days"]),
                    "products": [{"product_id": p["product_id"], "name": p["name"]} for p in prods],
                    "standards": [
                        {"damage_type": s["damage_type"], "is_non_human": s["is_non_human"].lower() == "true",
                         "threshold": s["threshold"]} for s in stds
                    ],
                })
            for sc in SCENARIOS:
                product = products[sc["product_id"]]
                order = orders[sc["order_id"]]
                rule = rules[product["category_id"]]
                rid = rule["rule_id"]
                wrows = [r.data() for r in session.run(_read_query("q_window.cypher"), rule_id=rid)]
                window = wrows[0]
                result = retrieve(
                    product_id=sc["product_id"], damage_types=[sc["damage_type"]],
                    signed_days=sc["signed_days"], session=session)
                # 判定优先级（结论全部来自图谱字段）
                if result["error"]:
                    decision = "需人工"
                    basis = f"error={result['error']}"
                elif sc["signed_days"] > window["days"]:
                    decision = window["outside_window_decision"]
                    basis = f"signed_days {sc['signed_days']} > window.days {window['days']} → 取 outside_window_decision"
                elif result["rule_evidence"] is not None:
                    decision = rule["decision"]
                    basis = f"窗口内且命中 {result['rule_evidence']['standard_id']} → 取 Rule.decision"
                else:
                    decision = "需人工"
                    basis = "窗口内且 rule_evidence 为 null → 需人工"
                cases.append({
                    "task_id": sc["task_id"],
                    "scope": "w4_A_side_proposal_NOT_Gold",
                    "query": sc["query"],
                    "image_name": sc["image_name"],
                    "image_path": f"vision/scenario_testset/{sc['image_name']}",
                    "product_id": sc["product_id"],
                    "product_name": product["name"],
                    "category_id": product["category_id"],
                    "order_id": sc["order_id"],
                    "signed_days": sc["signed_days"],
                    "damage_type": sc["damage_type"],
                    "gold_answer": decision,
                    "gold_path": result["path_nodes"],
                    "gold_hops": result["hops"],
                    "gold_conditions": {
                        "window_days": window["days"],
                        "damage_type": sc["damage_type"],
                        "product_id": sc["product_id"],
                    },
                    "rule_id": rid,
                    "rule_decision": rule["decision"],
                    "outside_window_decision": window["outside_window_decision"],
                    "rule_evidence": result["rule_evidence"],
                    "error": result["error"],
                    "decision_basis": basis,
                    "scenario_facts": sc["scenario_facts"],
                    "image_generation_brief": sc["note"],
                    "signed_date": order["signed_date"],
                    "needs_image": True,
                    "needs_D_review": True,
                })
    finally:
        driver.close()

    generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = {
        "generated": generated,
        "scope": "w4_A_side_scenario_proposal_NOT_Gold",
        "note": "不改 D 的 eval/input/tasks.json；本文件供 B 补图、D 复核后并入正式评测集。",
        "clusters": clusters,
        "tasks": cases,
    }
    json_path = Path(args.json)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [
        "# w4 七簇场景目录与新增标注建议（A 侧提案，NOT Gold）",
        "",
        f"> 生成：{generated}　|　脚本：`eval/w4/scenario_catalog.py`　|　图谱：w4 七簇 86/77",
        "> 说明：`eval/input/tasks.json` 是 D/组长的 20 条正式标注，A 只读不改；本文件 8 条为新增簇的补图/标注建议，",
        "> 供 B 生成对应图片、D 复核后决定是否并入正式评测集。",
        "",
        "## 1. 七簇场景清单",
        "",
        "| 簇 | 品类 | 触发商品 | 窗口 | 规则结论 | 窗口外结论 | 标准（damage_type / 非人为 / 阈值） |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c in clusters:
        prods = "、".join(f"{p['product_id']} {p['name']}" for p in c["products"])
        stds = "；".join(
            f"{s['damage_type']}/{'非人为' if s['is_non_human'] else '人为'}/{s['threshold']}" for s in c["standards"])
        md.append(
            f"| {c['rule_id']} {c['rule_name']} | {c['category_id']} | {prods} | {c['window_days']} 天 | "
            f"{c['decision']} | {c['outside_window_decision']} | {stds} |")
    md += [
        "",
        "## 2. 新增 8 条场景建议（2 条/新增簇；字段与 tasks.json 对齐）",
        "",
        "| task_id | 订单 | 商品 | 签收天数 | 破损类型 | 期望答案 | hops | 规则 | 窗口/证据 | 判定依据 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for t in cases:
        md.append(
            f"| {t['task_id']} | {t['order_id']} | {t['product_id']} {t['product_name']} | {t['signed_days']} | "
            f"{t['damage_type']} | **{t['gold_answer']}** | {t['gold_hops']} | {t['rule_id']} | "
            f"{t['gold_conditions']['window_days']} 天 / "
            f"{(t['rule_evidence'] or {}).get('standard_id', 'null')} | {t['decision_basis']} |")
    md += [
        "",
        "## 3. 逐条路径与补图说明",
        "",
    ]
    for t in cases:
        md.append(f"### {t['task_id']}　{t['product_id']} {t['product_name']} · {t['damage_type']}")
        md.append(f"- query：{t['query']}")
        md.append(f"- 期望：{t['gold_answer']}（hops={t['gold_hops']}，rule={t['rule_id']}）")
        md.append(f"- 路径：`{' → '.join(t['gold_path']) or '[]'}`")
        md.append(f"- 证据：`{json.dumps(t['rule_evidence'], ensure_ascii=False)}`")
        md.append(f"- 补图说明：{t['image_generation_brief']}；建议文件名 `{t['image_name']}`")
        md.append("")
    md += [
        "## 4. 复跑",
        "",
        "```bash",
        "python3 eval/w4/scenario_catalog.py",
        "```",
        "",
    ]
    md_path = Path(args.md)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(md), encoding="utf-8")
    print(f"已生成：{json_path}\n         {md_path}")
    print(f"七簇 {len(clusters)} 条规则 / {len(cases)} 条新增场景建议")
    for t in cases:
        print(f"{t['task_id']} {t['product_id']} {t['damage_type']} signed={t['signed_days']} → {t['gold_answer']} hops={t['gold_hops']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
