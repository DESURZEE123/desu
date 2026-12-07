#!/usr/bin/env python3
"""一次性打印某模块 SOURCE 子树的结构骨架（零 LLM、只读结构、不打值）。

写 builder 前跑一次，看完直接写——不要逐字段去 input.json 试探：

    python probe.py <SOURCE> [maxDepth]

例：python probe.py lshldModel        # 打印租赁物子树骨架，默认深度 4
    python probe.py lesseeBaseInfo 5  # 想看更深就传第二个参数

只打 keys / 类型 / dict 键数 / list 长度 / 首条字段名，**绝不打字段值**——
结构一目了然，又不会把数据读进上下文。字段含义与取数路径以 reference/<module>.md
+ 00_overview.md 第三节校正表为准；本脚本只帮你核对「字段真实存在、是 dict 还是 list」。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# 路径按本脚本自身位置推算（与 check_module.py / build_report.py 同一约定）：
#   本文件 = <APP_ROOT>/skills/ddr-report/scripts/probe.py
#   输入   = <APP_ROOT>/work/input.json
_HERE = Path(__file__).resolve().parent
_APP_ROOT = _HERE.parent.parent.parent
INPUT = _APP_ROOT / "work" / "input.json"

_MAX_LINES = 800  # 软上限，防止极深子树刷屏；触顶提示降深度


def skel(o, path, depth, maxd, out):
    """递归打印结构骨架。dict 下钻、list 只钻首条、标量只打类型不打值。"""
    if depth > maxd or len(out) >= _MAX_LINES:
        return
    if isinstance(o, dict):
        for k, v in o.items():
            p = path + "." + k if path else k          # 当前字段的点路径
            if isinstance(v, dict):
                out.append(p + "  dict(" + str(len(v)) + ")")
                skel(v, p, depth + 1, maxd, out)        # 字典：再往下递归
            elif isinstance(v, list):
                out.append(p + "  list(" + str(len(v)) + ")")
                if v:
                    skel(v[0], p + "[0]", depth + 1, maxd, out)  # 列表：只钻首条
            else:
                out.append(p + "  " + type(v).__name__)  # 标量：只打类型，绝不打值


def main() -> int:
    if len(sys.argv) < 2:
        print("用法: python probe.py <SOURCE> [maxDepth]")
        return 2
    source = sys.argv[1]
    maxd = int(sys.argv[2]) if len(sys.argv) > 2 else 4

    if not INPUT.exists():
        print("[FAIL] 找不到输入: " + str(INPUT))
        return 1

    with open(INPUT, encoding="utf-8") as f:
        data = json.load(f)

    subtree = data.get(source)
    if subtree is None:
        # SOURCE 在顶层不存在：明确告诉 agent，省得它以为是自己路径写错而反复试
        print("[NOTE] SOURCE " + source + " 在 input.json 顶层不存在（值为 null 或键缺失）。")
        print("       顶层可用的键有：")
        for k in data:
            print("         " + k)
        return 0

    out = []
    skel(subtree, source, 0, maxd, out)
    print("SOURCE " + source + " 骨架（深度≤" + str(maxd) + "，共 " + str(len(out)) + " 行）：")
    for line in out:
        print("  " + line)
    if len(out) >= _MAX_LINES:
        print("  ...（已达 " + str(_MAX_LINES) + " 行上限，可能未打全；需要更细就把 maxDepth 调小分段看）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
