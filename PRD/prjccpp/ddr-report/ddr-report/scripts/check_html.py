#!/usr/bin/env python3
"""HTML 结构自检（离线、零 LLM、不依赖 GT）。

产出 report.html 后跑本脚本，客观判断「有没有写崩」：
  1. 标签平衡：每种标签 open 计数 == close 计数
  2. class 合法：HTML 里的 report-* class 必须来自「CSS 样式 ∪ 引擎 render 实际产出」
     的并集（两者都是随技能分发的静态文件，不自造样式钩子）
  3. 安全：不含 <script> / on*= 事件属性 / 内联 style=
  4. 非空：report-module 容器数 > 0，文档壳完整（DOCTYPE/html/head/body/title）
  5. 数据形态泄漏：正文里不出现 Python dict/list 的 repr（如 `{'userName': 'x'}`、
     `['其它']`）、Python 字面量（`None` / `True` / `nan`）——这些是 builder 漏做
     字段加工的确定性证据
  6. 逐模块非空：每个 report-module__body 内必须有可见文本。第 4 项只保证「有容器」，
     抓不到「容器是空壳」（displayType 写错时 body 渲染为空，标题栏照样输出）

为什么 class 白名单要并上 render.py：引擎会产出一些**没有 CSS 规则的结构钩子**
（如 report-table-block）和**动态后缀类**（如 report-label-card--warning、
report-grid__cell--w-25），它们只出现在 render 源码里、不在 report.css。
只拿 CSS 当白名单会误报。故白名单 = CSS 类 ∪ render 源码里的 report-* 字面量，
动态后缀用「前缀匹配」放行（类名以某个以 - 结尾的白名单项开头即合法）。
不写死任何类名清单，引擎/CSS 变了自动跟随。

为什么无 GT 也能自检：一期没有黄金基准，但「结构正确性」可机械判定——
标签不平衡、自造 class、漏文档壳都是确定的 bug。数据语义对不对由 reference 规格保证。

用法：python check_html.py /app/work/report.html
退出码：全 PASS 返回 0，有 FAIL 返回 1。
校验逻辑抽在 check() 里，供 check_module.py（单模块自检）import 复用，保证两处口径一致。
"""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

# 自闭合标签：不计入 open/close 平衡
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
         "link", "meta", "param", "source", "track", "wbr"}

_HERE = Path(__file__).resolve().parent
_CSS_PATH = _HERE / "ddr_engine" / "report.css"
_RENDER_PATH = _HERE / "ddr_engine" / "render.py"
_HTML_TEMPLATE_PATH = _HERE / "ddr_engine" / "html_template.py"


def _allowed_classes() -> set[str]:
    """合法 report-* class 白名单 = CSS 样式类 ∪ 引擎源码里的 report-* 字面量。

    数据驱动：读随技能分发的 report.css / render.py / html_template.py，不写死清单。
    """
    allowed: set[str] = set()
    if _CSS_PATH.exists():
        css = re.sub(r"/\*.*?\*/", "", _CSS_PATH.read_text(encoding="utf-8"), flags=re.DOTALL)
        allowed |= set(re.findall(r"\.(report-[a-zA-Z_][\w-]*)", css))
    for src_path in (_RENDER_PATH, _HTML_TEMPLATE_PATH):
        if src_path.exists():
            allowed |= set(re.findall(r"report-[a-zA-Z_][\w-]*", src_path.read_text(encoding="utf-8")))
    return allowed


def _is_legal(cls: str, allowed: set[str]) -> bool:
    """精确命中，或以某个「以 - 结尾」的白名单项为前缀（动态后缀类）即合法。"""
    if cls in allowed:
        return True
    return any(cls != base and cls.startswith(base) for base in allowed if base.endswith("-"))


class _Counter(HTMLParser):
    """统计标签开合 + 收集 class + 检测 script/内联 style/事件属性 + 逐模块 body 文本。

    :author: zhouziyun 6218
    :date: 2026-11-19
    """

    def __init__(self) -> None:
        super().__init__()
        self.opened: dict[str, int] = {}
        self.closed: dict[str, int] = {}
        self.classes: set[str] = set()
        self.has_script = False
        self.inline_style = 0
        self.event_attr = 0
        self.module_count = 0
        # (module_key, body 内文本)：用于第 6 项「模块 body 非空」校验
        self.module_bodies: list[tuple[str, str]] = []
        self.depth = 0
        self._mod_key: str | None = None
        self._mod_depth = -1
        self._body_depth = -1
        self._body_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in _VOID:
            return
        self.opened[tag] = self.opened.get(tag, 0) + 1
        d = dict(attrs)
        if tag == "script":
            self.has_script = True
        if "style" in d:
            self.inline_style += 1
        for k in d:
            if k.startswith("on"):
                self.event_attr += 1
        cls = d.get("class")
        if cls:
            classes = cls.split()
            for c in classes:
                self.classes.add(c)
                if c == "report-module":
                    self.module_count += 1
            # 记录进入模块 / 模块 body 时的深度，endtag 回到该深度即闭合。
            # 只收 body 内文本：header 里的模块标题也算文本，一并收会让空模块假性通过。
            if "report-module" in classes and self._mod_key is None:
                self._mod_key = d.get("data-module-key") or "?"
                self._mod_depth = self.depth
            elif "report-module__body" in classes and self._mod_key is not None:
                self._body_depth = self.depth
                self._body_parts = []
        self.depth += 1

    def handle_data(self, data: str) -> None:
        if self._body_depth >= 0:
            self._body_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in _VOID:
            return
        self.closed[tag] = self.closed.get(tag, 0) + 1
        self.depth -= 1
        if self._body_depth >= 0 and self.depth == self._body_depth:
            self.module_bodies.append((self._mod_key or "?", "".join(self._body_parts)))
            self._body_parts = []
            self._body_depth = -1
        elif self._mod_key is not None and self.depth == self._mod_depth:
            self._mod_key = None
            self._mod_depth = -1


def _data_leaks(html_str: str) -> list[str]:
    """扫正文里的数据形态泄漏（第 5 项）。返回违规片段列表（最多几条）。

    只扫**可见正文**：先剥掉 <style>/<script>（CSS 里全是 {}，会误报），
    再去标签取文本节点。检测几类确定性错误：
      - Python dict/list 的 repr 泄漏：如 "{'userName': '武羽天'}"（builder 漏做 join/取字段）
      - Python 字面量当文本：None / True / False / nan（未做空值兜底）
      - 合计行「来源」当「值」泄漏：点号字段路径（loanSituation.companyLoanTotal.balance）、
        "=" 公式字面量（=16,732,700.00）、裸驼峰字段名（amountTotal）——SKILL.md §7 里
        summary 的值是「来源」（= 开头是字面常量、否则是点路径），引擎未解析时会原样漏出
    都是「结构合法但值是脏的」，前四项校验抓不到，必须单列。
    """
    body = re.sub(r"<(style|script)\b.*?</\1>", "", html_str, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", body)
    # HTML 实体还原，&#x27; 是 repr 里的单引号
    text = text.replace("&#x27;", "'").replace("&quot;", '"').replace("&#39;", "'")

    leaks: list[str] = []
    # dict repr：形如 {'k': ...} 或 [{'k':...}]，带引号键是铁证
    for m in re.finditer(r"[\[{]\s*'[^']+'\s*:", text):
        s = max(0, m.start() - 5)
        leaks.append("repr泄漏: " + re.sub(r"\s+", " ", text[s:m.start() + 40]).strip())
    # list repr：形如 ['其它'] / ['a', 'b']——元素带引号但**无冒号**，上一条抓不到。
    # 实测漏网案例：relationTypes 未 join 直接进 group，渲染成「与承租人关系： ['其它']」。
    for m in re.finditer(r"\[\s*'[^']+'(?:\s*,\s*'[^']+')*\s*\]", text):
        leaks.append("list-repr泄漏: " + m.group(0))
    # 裸 Python 字面量作整格文本（前后是空白/边界，避免误伤 None 出现在正常词中）
    for m in re.finditer(r"(?:^|\s)(None|True|False|nan|NaN)(?:\s|$)", text):
        leaks.append(f"字面量泄漏: {m.group(1)!r}")
    # 合计行「来源」泄漏：这类一定是**整格**就是一个路径/公式（不会嵌在句子里），
    # 故按文本节点逐格判，精度最高——剥标签后每个 >...< 片段独立检查，且只匹配 ASCII
    # 形状，中文/金额/日期/机构编码(B6994)/合同号(JFL22C01L006682) 都不会误伤。
    for frag in re.findall(r">([^<]+)<", body):
        v = frag.strip()
        if not v:
            continue
        # "=" 开头的公式字面量（如 "=16,732,700.00"）：引擎没剥前缀
        if re.match(r"^=[0-9,.\-]", v):
            leaks.append(f"公式字面量泄漏: {v}")
        # 点号字段路径（如 "loanSituation.companyLoanTotal.balance"）：至少一段含驼峰
        # （小写紧跟大写），排除版本号/网址/纯数字段
        elif re.match(r"^[A-Za-z]\w*(?:\.[A-Za-z]\w*)+$", v) and re.search(r"[a-z][A-Z]", v):
            leaks.append(f"字段路径泄漏: {v}")
        # 整格是裸驼峰字段名（如 "amountTotal"）：小写开头的严格驼峰，排除大写/带数字的码值
        elif re.match(r"^[a-z]+(?:[A-Z][a-z0-9]+)+$", v):
            leaks.append(f"字段名泄漏: {v}")
    # 去重，最多报 8 条
    seen: list[str] = []
    for x in leaks:
        if x not in seen:
            seen.append(x)
    return seen[:8]


def check(html_str: str) -> tuple[list[str], _Counter]:
    """对 HTML 文本跑全部六项校验。返回 (failures, 计数器)。

    failures 为空即 PASS。返回计数器是为了让调用方打印摘要（模块数/class 种类）。
    check_module.py 复用它对「单模块试装文档」做同口径校验。
    """
    c = _Counter()
    c.feed(html_str)

    failures: list[str] = []

    # 1. 标签平衡
    unbalanced = {t: (c.opened.get(t, 0), c.closed.get(t, 0))
                  for t in set(c.opened) | set(c.closed)
                  if c.opened.get(t, 0) != c.closed.get(t, 0)}
    if unbalanced:
        failures.append(f"标签不平衡: {unbalanced}")

    # 2. class 白名单（只校验 report- 前缀的，其余如布局类不管）
    allowed = _allowed_classes()
    if allowed:
        illegal = {cl for cl in c.classes if cl.startswith("report-") and not _is_legal(cl, allowed)}
        if illegal:
            failures.append(f"非法 class（CSS 与引擎都无，疑似自造）: {sorted(illegal)}")

    # 3. 安全
    if c.has_script:
        failures.append("含 <script> 标签")
    if c.inline_style:
        failures.append(f"含内联 style= 属性 {c.inline_style} 处（规格禁止）")
    if c.event_attr:
        failures.append(f"含 on*= 事件属性 {c.event_attr} 处")

    # 4. 文档壳 + 非空
    for marker in ("<!DOCTYPE html>", "<html", "<head>", "<body>", "<title>", "</html>"):
        if marker.lower() not in html_str.lower():
            failures.append(f"文档壳缺失: {marker}")
    if c.module_count == 0:
        failures.append("没有任何 report-module 容器（报告为空）")

    # 5. 数据形态泄漏（builder 漏做字段加工的确定性证据）
    leaks = _data_leaks(html_str)
    if leaks:
        failures.append("数据形态泄漏（builder 未加工原始结构）: " + "; ".join(leaks))

    # 6. 逐模块非空。module_count > 0 只说明「有容器」，不说明「容器里有东西」：
    # 实测出现过 builder 的 displayType 全部写错 → body 渲染成空串 → 产出只有
    # 标题栏的空章节，而前五项全 PASS。判据用 body 内**文本**而非 class：
    # render_direct 顶层只产出 report-kv，按 report-block 判会误伤。
    empty_modules = [key for key, txt in c.module_bodies if not txt.strip()]
    if empty_modules:
        failures.append(f"模块 body 为空（builder 存在但没渲染出任何内容）: {empty_modules}")

    return failures, c


def main() -> int:
    if len(sys.argv) < 2:
        print("用法: python check_html.py <report.html>")
        return 2
    path = Path(sys.argv[1])
    if not path.exists():
        print(f"[FAIL] 文件不存在: {path}")
        return 1

    html_str = path.read_text(encoding="utf-8")
    failures, c = check(html_str)

    print(f"自检 {path.name}  大小={len(html_str)} 字节  模块数={c.module_count}  "
          f"class 种类={len(c.classes)}")
    if failures:
        print(f"\n[FAIL] {len(failures)} 项未通过:")
        for f in failures:
            print(f"  ✗ {f}")
        return 1
    print("\n[PASS] 结构自检全通过（标签平衡 / class 合法 / 无脚本内联 / 文档壳完整）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
