#!/usr/bin/env python3
# author: zhouziyun 6218
# version: 1.0
# since: 2026-11-20
"""fan-in 后的**只读**确定性闸门（零 LLM、不写盘、不碰 builders）。

在 build_module ×N 与 produce_report 之间由 verify_report 节点调用。目的：把
「哪些模块的 builder 没写出来 / 写了但渲染崩 / 渲染成空 / MODULE_INDEX 撞号」
这些**机械可判定**的问题，在唤起总装 agent 之前先查清楚，结果原样记进
State.verify_failures 透传到最终结构化输出——本闸门**不改控制流、不重跑**，
produce_report 照常运行（先验证主流程不引入额外影响）。

为什么不直接用 build_report.py + check_html.py：
  · build_report 会真写 report.html（有副作用），且对缺失的 builder 无从知晓
    （glob 只看到「已存在的文件」，数不出「该有却没有的」）。
  · check_html 校验的是已渲染产物，抓不到「builder 根本没生成」。
  本脚本补上这两类盲区：清单差集 + 逐模块隔离试跑 + 撞号检测，全部只读。

退出码：无问题 0，有任一问题 1（供调用方判 _parse_exit）。问题清单打到 stdout，
每条带 [MISSING]/[BUILD_FAIL]/[EMPTY]/[DUP_INDEX] 前缀，便于上层归类。
"""

from __future__ import annotations

import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

# 路径按本脚本自身位置推算（与 build_report.py / check_module.py 同一约定）：
#   本文件 = <APP_ROOT>/skills/ddr-report/scripts/verify_builders.py
#   引擎   = 同目录 ddr_engine/
#   工作区 = <APP_ROOT>/work/
_HERE = Path(__file__).resolve().parent
_APP_ROOT = _HERE.parent.parent.parent
sys.path.insert(0, str(_HERE))
from ddr_engine.dsl import build_from_spec  # noqa: E402
from ddr_engine.render import render_blocks  # noqa: E402

WORK = _APP_ROOT / "work"
INPUT = WORK / "input.json"
BUILDERS = WORK / "builders"
SKILL_REF = _HERE.parent / "reference"

# reference/ 下的基础设施文件（非业务模块），与 node.py 的 _INFRA_PREFIXES 同口径
_INFRA_PREFIXES = ("00_", "block_", "style_")


def _expected_modules() -> list[str]:
    """应有的模块清单 = reference/ 下的 <module>.md（排除基础设施文件）。

    与 node.py discover_modules() 同口径：模块名即 reference md 的 stem，
    builder 文件名 = builders/<module>.py。
    """
    if not SKILL_REF.is_dir():
        return []
    return sorted(p.stem for p in SKILL_REF.glob("*.md")
                  if not p.stem.startswith(_INFRA_PREFIXES))


def _load_builder(path: Path):
    """按文件加载单个 builder 模块（与 build_report._load_builders 同款隔离加载）。"""
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def verify() -> list[str]:
    """跑全部只读检查，返回问题清单（空 = 全通过）。"""
    problems: list[str] = []

    expected = _expected_modules()
    present = sorted(p.stem for p in BUILDERS.glob("*.py")
                     if not p.stem.startswith("_")) if BUILDERS.is_dir() else []

    # 1. 清单差集：该有却没有的 builder（branch 烧满预算 / 用 execute 写歪了路径都会致此）
    for missing in sorted(set(expected) - set(present)):
        problems.append(f"[MISSING] builder 缺失: builders/{missing}.py 不存在")

    try:
        with open(INPUT, encoding="utf-8") as f:
            customer_info = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        problems.append(f"[INPUT] 无法读取 {INPUT}: {e}")
        return problems

    # 2. 逐模块隔离试跑：build_from_spec → render_blocks，单模块异常不连累其余
    #    MODULE_INDEX 一并收集，供第 3 项撞号检测
    index_map: dict[int, list[str]] = defaultdict(list)
    for name in present:
        path = BUILDERS / f"{name}.py"
        try:
            mod = _load_builder(path)
        except Exception as e:  # noqa: BLE001
            problems.append(f"[BUILD_FAIL] {name}: 加载/import 失败 {type(e).__name__}: {e}")
            continue

        index = getattr(mod, "MODULE_INDEX", None)
        if isinstance(index, int):
            index_map[index].append(getattr(mod, "MODULE_KEY", name))

        try:
            blocks = build_from_spec(customer_info, mod)
            body = render_blocks(blocks) if blocks else ""
        except Exception as e:  # noqa: BLE001
            # 只留异常摘要不带 traceback：本清单要透传进最终结构化输出，长栈会撑大 JSON；
            # 异常消息本身已含定位信息（displayType 写错会带上 blockKey 和合法值清单）。
            problems.append(
                f"[BUILD_FAIL] {name}: build/render 抛异常 {type(e).__name__}: {e}")
            continue

        # blocks 非空但渲染为空 = displayType 全错之类的静默退化（见 render_block 注释）
        if blocks and not body.strip():
            problems.append(
                f"[EMPTY] {name}: blocks={len(blocks)} 但渲染 body 为空"
                f"（疑似 displayType 写错）")
        # SOURCE 缺失致 blocks 为空是合法的（整模块不输出），不计为问题

    # 3. MODULE_INDEX 撞号：同一 index 被多个模块声明 → 总装排序结果不确定
    for index, keys in sorted(index_map.items()):
        if len(keys) > 1:
            problems.append(f"[DUP_INDEX] MODULE_INDEX={index} 被多个模块占用: {sorted(keys)}")

    return problems


def main() -> int:
    problems = verify()
    expected = _expected_modules()
    present = sorted(p.stem for p in BUILDERS.glob("*.py")
                     if not p.stem.startswith("_")) if BUILDERS.is_dir() else []
    print(f"verify_builders: 应有 {len(expected)} 个模块，builders/ 下实有 {len(present)} 个")
    if not problems:
        print("[PASS] 清单完整、逐模块可渲染、无 MODULE_INDEX 撞号")
        return 0
    print(f"\n[FAIL] 发现 {len(problems)} 项问题:")
    for p in problems:
        print(f"  ✗ {p}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
