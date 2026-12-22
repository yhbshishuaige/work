#!/usr/bin/env python3
"""w4 七簇完整链路图渲染（数据来自真实 Neo4j，不手画假节点）。

输出：
- docs/screenshots/w4_graph_7clusters.png：4×2 面板布局，7 个规则簇（R1–R7）各一块，
  每块完整画出 Product→Category→Rule→Window 与 Rule→Standard 链路；右下角为
  C_DIGITAL / C_FRESH 的 E02 对照块（无规则）。
- docs/w4/graph_7clusters.json：图数据快照（节点 / 关系 / 七簇摘要），供核对。

用法：
    python3 eval/w4/render_7clusters.py
    python3 eval/w4/render_7clusters.py --out docs/screenshots/w4_graph_7clusters.png
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "graph"))
from retrieval import load_env, _open_driver  # noqa: E402

DEFAULT_OUT = ROOT / "docs" / "screenshots" / "w4_graph_7clusters.png"
DEFAULT_JSON = ROOT / "docs" / "w4" / "graph_7clusters.json"

# 7 簇配色（浅底 + 深色边框/标题）
CLUSTER_COLORS = {
    "R1": ("#EAF2FF", "#2F5FB3"),
    "R2": ("#FFF3E3", "#B36A1F"),
    "R3": ("#FDEBEC", "#B03A3A"),
    "R4": ("#F3ECFF", "#6B46A8"),
    "R5": ("#E9F7F1", "#257A5A"),
    "R6": ("#E8F6FA", "#1F7187"),
    "R7": ("#FFF0F7", "#A63B72"),
}


def setup_font() -> None:
    for path in (
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    ):
        if Path(path).is_file():
            font_manager.fontManager.addfont(path)
    # matplotlib 读取 TTC 时注册名为 Noto Sans CJK JP（含简体字形）
    plt.rcParams["font.family"] = "Noto Sans CJK JP"
    plt.rcParams["axes.unicode_minus"] = False


def box(ax, x, y, w, h, title, lines, face, edge, title_color="#1F3864",
        title_fs=6.4, line_fs=5.5):
    ax.add_patch(FancyBboxPatch(
        (x - w / 2, y - h / 2), w, h,
        boxstyle="round,pad=0.008,rounding_size=0.030",
        linewidth=1.15, edgecolor=edge, facecolor=face, zorder=2,
    ))
    ax.text(x, y + h / 2 - 0.030, title, ha="center", va="top", fontsize=title_fs,
            color=title_color, fontweight="bold", zorder=3)
    if lines:
        ax.text(x, y - h / 2 + 0.024, "\n".join(lines), ha="center", va="bottom",
                fontsize=line_fs, color="#263248", linespacing=1.22, zorder=3)


def arrow(ax, start, end, color="#6B7894"):
    ax.add_patch(FancyArrowPatch(
        start, end, arrowstyle="-|>", mutation_scale=8.5, linewidth=1.05,
        color=color, shrinkA=1.5, shrinkB=1.5, zorder=1.5,
    ))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="w4 七簇完整链路图渲染（Neo4j 实测数据）")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--json-out", default=str(DEFAULT_JSON))
    parser.add_argument("--env-file", default=str(ROOT / ".env"))
    args = parser.parse_args(argv)

    env = load_env(Path(args.env_file))
    driver = _open_driver(env)
    try:
        with driver.session(database=env["NEO4J_DATABASE"]) as s:
            rules = [r.data() for r in s.run(
                """
                MATCH (r:Rule)-[:HasWindow]->(w:Window)
                MATCH (c:Category)-[:AppliesTo]->(r)
                OPTIONAL MATCH (r)-[:HasStandard]->(st:Standard)
                OPTIONAL MATCH (p:Product)-[:BelongsTo]->(c)
                WITH r, w, c, collect(DISTINCT st) AS standards, collect(DISTINCT p) AS products
                RETURN r.rule_id AS rule_id, r.rule_name AS rule_name, r.decision AS decision,
                       r.outside_window_decision AS outside_window_decision,
                       c.category_id AS category_id, c.name AS category_name,
                       w.window_id AS window_id, w.days AS days, w.start_from AS start_from,
                       [x IN standards | {standard_id: x.standard_id, damage_type: x.damage_type,
                                          is_non_human: x.is_non_human, threshold: x.threshold}] AS standards,
                       [x IN products | {product_id: x.product_id, name: x.name}] AS products
                ORDER BY r.rule_id
                """
            )]
            e02_categories = [r.data() for r in s.run(
                """
                MATCH (c:Category)
                WHERE NOT (c)-[:AppliesTo]->(:Rule)
                OPTIONAL MATCH (p:Product)-[:BelongsTo]->(c)
                OPTIONAL MATCH (o:Order)-[:RefersTo]->(p)
                WITH c, collect(DISTINCT p) AS products, collect(DISTINCT o) AS orders
                RETURN c.category_id AS category_id, c.name AS category_name,
                       [x IN products | {product_id: x.product_id, name: x.name}] AS products,
                       size(orders) AS orders
                ORDER BY c.category_id
                """
            )]
            order_counts = {
                r["product_id"]: r["orders"]
                for r in s.run(
                    "MATCH (o:Order)-[:RefersTo]->(p:Product) "
                    "RETURN p.product_id AS product_id, count(o) AS orders"
                )
            }
            node_count = s.run("MATCH (n) RETURN count(n) AS c").single()["c"]
            rel_count = s.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]
    finally:
        driver.close()

    rules.sort(key=lambda x: x["rule_id"])
    for rule in rules:
        rule["products"].sort(key=lambda x: x["product_id"])
        rule["standards"].sort(key=lambda x: (x["damage_type"], x["standard_id"]))
    for cat in e02_categories:
        cat["products"].sort(key=lambda x: x["product_id"])

    setup_font()
    fig = plt.figure(figsize=(21.5, 11.8), dpi=180, facecolor="white")
    fig.suptitle(
        f"w4 图谱布局 · 7 条规则簇完整正常链路（Neo4j 实测：{node_count} 节点 / {rel_count} 关系）",
        fontsize=17, fontweight="bold", color="#14213D", y=0.986,
    )
    fig.text(
        0.5, 0.961,
        "7 簇（R1–R7）每簇均含 Product→Category→Rule→Window 与 Rule→Standard；"
        "C_DIGITAL / C_FRESH 保留无规则 E02 对照；节点/关系类型与 w1–w3 一致",
        ha="center", va="top", fontsize=9.5, color="#4B5872",
    )
    fig.text(
        0.5, 0.012,
        "关系图例：Product -[:BelongsTo]-> Category -[:AppliesTo]-> Rule；"
        "Rule -[:HasWindow]-> Window；Rule -[:HasStandard]-> Standard；Order -[:RefersTo]-> Product（订单数标在商品框）",
        ha="center", va="bottom", fontsize=8.2, color="#56647C",
    )

    # 4×2 面板：上排 R1–R4，下排 R5–R7 + E02 对照
    positions = [
        (0.018, 0.520, 0.232, 0.412), (0.257, 0.520, 0.232, 0.412),
        (0.496, 0.520, 0.232, 0.412), (0.735, 0.520, 0.247, 0.412),
        (0.018, 0.070, 0.232, 0.412), (0.257, 0.070, 0.232, 0.412),
        (0.496, 0.070, 0.232, 0.412), (0.735, 0.070, 0.247, 0.412),
    ]
    panels = rules + [None]

    for idx, rule in enumerate(panels):
        left, bottom, width, height = positions[idx]
        ax = fig.add_axes([left, bottom, width, height])
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")

        if rule is not None:
            rid = rule["rule_id"]
            face, edge = CLUSTER_COLORS.get(rid, ("#F2F2F2", "#555555"))
            ax.add_patch(FancyBboxPatch(
                (0.005, 0.005), 0.99, 0.99,
                boxstyle="round,pad=0.005,rounding_size=0.018",
                facecolor=face, edgecolor=edge, linewidth=1.35, alpha=0.58, zorder=0,
            ))
            ax.text(0.018, 0.985,
                    f"{rid} · {rule['category_name']} · {rule['days']} 天 · 结论 {rule['decision']}",
                    ha="left", va="top", fontsize=10.0, fontweight="bold", color=edge)
            ax.text(0.018, 0.938,
                    f"{rule['rule_name']}｜窗口 {rule['window_id']}（{rule['start_from']}起算）｜窗外 {rule['outside_window_decision']}",
                    ha="left", va="top", fontsize=6.8, color="#4D5B72")

            xs = {"product": 0.115, "category": 0.330, "rule": 0.565, "window": 0.855, "std": 0.855}
            widths = {"product": 0.185, "category": 0.205, "rule": 0.215, "window": 0.265, "std": 0.270}

            # 商品（2 个/簇，上下排布）
            products = rule["products"]
            pys = [0.705, 0.315][:len(products)] if len(products) > 1 else [0.52]
            product_ys = []
            for p, y in zip(products, pys):
                cnt = order_counts.get(p["product_id"], 0)
                box(ax, xs["product"], y, widths["product"], 0.205,
                    f"Product:{p['product_id']}", [p["name"], f"订单 ×{cnt}"],
                    "white", edge, edge, title_fs=5.9, line_fs=5.1)
                product_ys.append(y)

            box(ax, xs["category"], 0.51, widths["category"], 0.300,
                f"Category:{rule['category_id']}", [rule["category_name"]],
                "white", edge, edge, title_fs=5.8, line_fs=5.6)
            box(ax, xs["rule"], 0.51, widths["rule"], 0.360,
                f"Rule:{rid}", [rule["rule_name"], f"结论 {rule['decision']}"],
                "white", edge, edge, title_fs=6.0, line_fs=5.3)
            box(ax, xs["window"], 0.760, widths["window"], 0.195,
                f"Window:{rule['window_id']}",
                [f"{rule['days']} 天 · {rule['start_from']}起算", f"窗外结论 {rule['outside_window_decision']}"],
                "white", edge, edge, title_fs=5.9, line_fs=5.2)

            # 标准（最多 4 个，纵向均匀排布）
            standards = rule["standards"]
            n = max(1, len(standards))
            top, bottom_y = 0.635, 0.065
            slot_h = (top - bottom_y) / n
            box_h = min(0.165, slot_h - 0.012)
            std_centers = []
            for j, st in enumerate(standards):
                cy = top - slot_h * (j + 0.5)
                non_human = "非人为" if st["is_non_human"] else "人为"
                box(ax, xs["std"], cy, widths["std"], box_h,
                    f"Standard:{st['standard_id']}",
                    [f"{st['damage_type']}｜{non_human}", st["threshold"]],
                    "white", edge, edge, title_fs=5.2, line_fs=4.8)
                std_centers.append(cy)

            # 边（箭头方向 = 关系方向；关系类型见图例）
            for y in product_ys:
                arrow(ax, (xs["product"] + widths["product"] / 2, y),
                      (xs["category"] - widths["category"] / 2, 0.51), color=edge)
            arrow(ax, (xs["category"] + widths["category"] / 2, 0.51),
                  (xs["rule"] - widths["rule"] / 2, 0.51), color=edge)
            arrow(ax, (xs["rule"] + widths["rule"] / 2, 0.555),
                  (xs["window"] - widths["window"] / 2, 0.750), color=edge)
            for cy in std_centers:
                arrow(ax, (xs["rule"] + widths["rule"] / 2, 0.475),
                      (xs["std"] - widths["std"] / 2, cy), color=edge)
        else:
            edge = "#7C8796"
            ax.add_patch(FancyBboxPatch(
                (0.005, 0.005), 0.99, 0.99,
                boxstyle="round,pad=0.005,rounding_size=0.018",
                facecolor="#F3F4F6", edgecolor=edge, linewidth=1.2, alpha=0.75, zorder=0,
            ))
            ax.text(0.018, 0.985, "E02 对照 · 无规则品类（保留 w2/w3 口径）",
                    ha="left", va="top", fontsize=9.6, fontweight="bold", color="#4D5B72")
            ax.text(0.018, 0.938, "C_DIGITAL 电脑办公 · C_FRESH 生鲜果蔬｜查询 0 行 → hops=0 + error=E02",
                    ha="left", va="top", fontsize=6.8, color="#5D697C")
            cat_ys = [0.33, 0.69]
            for ci, cat in enumerate(e02_categories[:2]):
                cy = cat_ys[ci] if ci < len(cat_ys) else 0.5
                box(ax, 0.50, cy, 0.28, 0.265, f"Category:{cat['category_id']}",
                    [f"{cat['category_name']} · 订单 ×{cat['orders']}"],
                    "white", edge, edge, title_fs=5.9, line_fs=5.4)
                prods = cat["products"][:2]
                for pi, p in enumerate(prods):
                    py = cy + (0.105 if pi == 0 else -0.105)
                    cnt = order_counts.get(p["product_id"], 0)
                    box(ax, 0.145, py, 0.235, 0.145, f"Product:{p['product_id']}",
                        [p["name"], f"订单 ×{cnt}"], "white", edge, edge, title_fs=5.3, line_fs=4.7)
                    arrow(ax, (0.145 + 0.1175, py), (0.50 - 0.14, cy), color=edge)
            box(ax, 0.82, 0.51, 0.29, 0.32, "无 Rule 节点",
                ["retrieve() → 空路径", "hops = 0", "error = E02", "decide → 需人工"],
                "#FFFFFF", edge, "#A03A3A", title_fs=6.4, line_fs=5.6)
            ax.text(0.5, 0.045,
                    "既有 20 条标注中的 4 条 E02 样本（P007–P010）保持不变；新规则只追加到 R4–R7 新品类",
                    ha="center", va="bottom", fontsize=6.3, color="#58657A")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180, facecolor="white")
    plt.close(fig)

    snapshot = {
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source": "Neo4j (live query)",
        "node_count": node_count,
        "rel_count": rel_count,
        "clusters": rules,
        "e02_categories": e02_categories,
        "order_counts": order_counts,
    }
    json_path = Path(args.json_out)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已生成图：{out_path}")
    print(f"图数据快照：{json_path}")
    print(f"实测节点/关系：{node_count}/{rel_count}；7 簇：" + "、".join(
        f"{r['rule_id']}({len(r['products'])}商品/{len(r['standards'])}标准)" for r in rules))
    return 0


if __name__ == "__main__":
    sys.exit(main())
