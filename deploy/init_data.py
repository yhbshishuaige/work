#!/usr/bin/env python3
"""A2-5 / E2-5 对接入口：容器内自动初始化（schema + seed + 校验 + 报告）。

E 的 compose 只需在 neo4j healthy 后执行：
    python deploy/init_data.py --wait 180 --reset
本脚本不复制灌数逻辑，直接调用 graph/init_graph.py，保证“同一份脚本本机/容器行为一致”。

退出码：0 成功；1 数据错误；2 连接失败（与 init_graph.py 一致）。
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "graph" / "init_graph.py"


def main() -> int:
    if not TARGET.is_file():
        print(f"找不到 {TARGET}", file=sys.stderr)
        return 1
    # init_graph.py 的 main() 自带 argparse；这里把参数原样转交
    module = runpy.run_path(str(TARGET), run_name="__a2_init__")
    # runpy 以非 __main__ 名字执行时不会自动调用 main，这里显式调用
    return int(module["main"](sys.argv[1:]))


if __name__ == "__main__":
    sys.exit(main())
