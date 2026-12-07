#!/usr/bin/env python3
"""单模块全链路自检（离线、零 LLM、不碰别人的 builder、不总装）。

fan-out 期间每个子 agent 写完自己的 builder 后**必须**跑本脚本到 PASS 才算完成：

    python check_module.py /app/work/builders/<module>.py

它把这一个 builder 单独走完整条链路——build_from_spec → render_blocks →
wrap_module → wrap_document（占位 title）→ check_html.check()——校验口径与
fan-in 时对最终 report.html 跑的 check_html.py **完全一致**。所以这里 PASS
等价于「该模块装进最终报告后结构自检必 PASS」。

为什么不直接跑 build_report.py 自检：它 glob 加载 builders/ 下**所有**文件，
并发期间邻居的半成品会让它整体崩溃，误导你以为是自己的错。本脚本只加载
argv[1] 这一个文件。

退出码：PASS/SKIP=0，FAIL=1。SKIP 表示 SOURCE 缺失或产出为空（整模块不输出），
这是合法的，无需修复。
"""

from __future__ import annotations

import importlib.util
import json
import sys
import traceback
from pathlib import Path

# 路径按本脚本自身位置推算（与 build_report.py 同一约定，无需参数/环境变量）：
#   本文件   = <APP_ROOT>/skills/ddr-report/scripts/check_module.py
#   引擎     = 同目录 ddr_engine/ + check_html.py
#   工作区   = <APP_ROOT>/work/
_HERE = Path(__file__).resolve().parent
_APP_ROOT = _HERE.parent.parent.parent
sys.path.insert(0, str(_HERE))
from check_html import check  # noqa: E402
from ddr_engine import html_template  # noqa: E402
from ddr_engine.dsl import build_from_spec  # noqa: E402
from ddr_engine.render import render_blocks  # noqa: E402

INPUT = _APP_ROOT / "work" / "input.json"


def main() -> int:
    if len(sys.argv) < 2:
        print("用法: python check_module.py /app/work/builders/<module>.py")
        return 2
    builder_path = Path(sys.argv[1])
    name = builder_path.stem
    if not builder_path.exists():
        print(f"[FAIL] builder 不存在: {builder_path}")
        return 1

    try:
        with open(INPUT, encoding="utf-8") as f:
            customer_info = json.load(f)

        spec = importlib.util.spec_from_file_location(name, builder_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        blocks = build_from_spec(customer_info, mod)
        if not blocks:
            print(f"[SKIP] {name}: SOURCE 缺失或产出为空 → 整模块不输出（合法，无需修复）")
            return 0

        key = getattr(mod, "MODULE_KEY", name)
        title = getattr(mod, "MODULE_TITLE", key)
        body = render_blocks(blocks)
        doc = html_template.wrap_document("模块自检",
                                          [html_template.wrap_module(title, key, body)])
        failures, counter = check(doc)
    except Exception:  # noqa: BLE001
        # builder 语法错误 / 取数路径崩 / 渲染崩都算 FAIL：错误留在子 agent 自己的
        # 上下文里就地消化，而不是拖到 fan-in 由主 agent 代修
        print(f"[FAIL] {name}: 构建/渲染抛异常（是你这个 builder 的问题）：")
        traceback.print_exc(limit=8)
        return 1

    print(f"自检 {name}  blocks={len(blocks)}  文档大小={len(doc)} 字节  "
          f"class 种类={len(counter.classes)}")
    if failures:
        print(f"\n[FAIL] {len(failures)} 项未通过:")
        for f in failures:
            print(f"  ✗ {f}")
        return 1
    print("\n[PASS] 单模块全链路自检通过（与 fan-in 的 check_html 同口径）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
