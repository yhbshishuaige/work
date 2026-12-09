#!/usr/bin/env python3
"""w3 交付④（边界 case）：窗口边界实测——第 N 天=窗口内（含边界）、第 N+1 天=窗口外。

覆盖三条规则的窗口边界（R1=7、R2=15、R3=7），逐例记录：
  retrieve() 实跑 hops / path / rule_evidence / error + q_window 的窗口天数与
  outside_window_decision（窗口外结论只来自图谱字段，不硬编码）。

用法：
    python3 eval/w3/boundary_cases.py --out eval/before/boundary_cases.md
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "graph"))
from retrieval import load_env, _open_driver, retrieve, _read_query  # noqa: E402

# (case_id, product_id, damage_type, signed_days, 期望hops, 期望证据, 说明)
CASES = [
    ("B01", "P001", "裂痕", 6, 4, True, "R1 窗口内（7-1 天）→ 4 跳取标准"),
    ("B02", "P001", "裂痕", 7, 4, True, "R1 第 7 天=边界当天，含边界 → 4 跳（对应 t_003/t_006 题面）"),
    ("B03", "P001", "裂痕", 8, 3, False, "R1 第 8 天=窗口外第 1 天 → 3 跳，结论取 outside_window_decision"),
    ("B04", "P002", "裂痕", 9, 3, False, "R1 第 9 天窗口外（对应 t_004 题面）"),
    ("B05", "P003", "包装破损", 14, 3, False, "R2 第 14 天窗口内，但家电无包装破损标准 → 3 跳+证据 null（标准未覆盖，非窗口外）"),
    ("B06", "P003", "缺件", 15, 3, False, "R2 第 15 天=边界当天，窗口内；家电缺件无标准 → 3 跳（对应 t_010 题面）"),
    ("B07", "P003", "缺件", 16, 3, False, "R2 第 16 天=窗口外第 1 天 → 3 跳，结论取 outside_window_decision"),
    ("B08", "P004", "无明显破损", 15, 4, True, "R2 第 15 天边界当天 + 家电唯一标准（无明显破损）→ 4 跳"),
    ("B09", "P005", "裂痕", 7, 3, False, "R3 第 7 天边界当天，窗口内；服饰裂痕无标准 → 3 跳+证据 null"),
    ("B10", "P005", "裂痕", 8, 3, False, "R3 第 8 天窗口外 → 3 跳（对应 t_015 题面），结论取 outside_window_decision"),
    ("B11", "P006", "无明显破损", 2, 3, False, "R3 窗口内但服饰无'无明显破损'标准 → 3 跳（对应 t_016 题面）"),
    ("B12", "P007", "裂痕", 30, 0, False, "C_DIGITAL 无规则 → 空路径+E02（对应 t_017 场景，不崩不 500）"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    env = load_env(ROOT / ".env")
    driver = _open_driver(env)
    rows = []
    fails = 0
    try:
        with driver.session(database=env["NEO4J_DATABASE"]) as s:
            windows = {}
            for rid in ("R1", "R2", "R3"):
                w = [r.data() for r in s.run(_read_query("q_window.cypher"), rule_id=rid)][0]
                windows[rid] = w
            for cid, pid, dt, days, exp_hops, exp_ev, note in CASES:
                res = retrieve(product_id=pid, damage_types=[dt], signed_days=days, session=s)
                has_ev = res["rule_evidence"] is not None
                ok = res["hops"] == exp_hops and has_ev == exp_ev
                fails += (not ok)
                rid = res["rule_ids"][0] if res["rule_ids"] else None
                rows.append({"case": cid, "product_id": pid, "damage_type": dt, "signed_days": days,
                             "expected_hops": exp_hops, "actual_hops": res["hops"],
                             "expected_evidence": exp_ev, "actual_evidence": res["rule_evidence"],
                             "path_nodes": res["path_nodes"], "error": res["error"],
                             "window": windows.get(rid), "note": note, "pass": ok})
    finally:
        driver.close()

    md = [f"# 窗口边界 case 实测（第 N 天含边界 / 第 N+1 天窗口外）", "",
          f"> 生成：{datetime.now():%Y-%m-%d %H:%M:%S}　|　脚本：`eval/w3/boundary_cases.py`　|　实例：`{env['NEO4J_URI']}`",
          f"> 口径：`signed_days > window.days` 才算窗口外（第 N 天=窗口内）；窗口外结论取 `Rule.outside_window_decision`，不硬编码。", "",
          "| case | 商品 | 破损 | 签收天数 | 期望 hops | 实测 hops | 证据 | error | 结论 |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        ev = (r["actual_evidence"] or {}).get("standard_id", "null")
        md.append(f"| {r['case']} | {r['product_id']} | {r['damage_type']} | {r['signed_days']} | "
                  f"{r['expected_hops']} | {r['actual_hops']} | {ev} | {r['error']} | "
                  f"{'PASS' if r['pass'] else 'FAIL'} |")
    md += ["", "## 逐例证据", ""]
    for r in rows:
        md += [f"### {r['case']}　{'PASS' if r['pass'] else 'FAIL'}　{r['note']}",
               f"- 实跑路径：`{' → '.join(r['path_nodes']) or '[]'}`",
               f"- rule_evidence：`{json.dumps(r['actual_evidence'], ensure_ascii=False)}`",
               f"- 窗口（q_window 实查）：`{json.dumps(r['window'], ensure_ascii=False)}`", ""]
    md += [f"## 汇总：{len(rows) - fails}/{len(rows)} PASS", ""]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(md), encoding="utf-8")
    out.with_suffix(".json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"边界 case：{len(rows) - fails}/{len(rows)} PASS")
    print(f"已生成：{out}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())