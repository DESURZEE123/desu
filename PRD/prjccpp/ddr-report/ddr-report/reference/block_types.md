# Block 类型与 JSON Schema（L1 产出物 · 引擎契约）

> 本文件是**全部 displayType 的唯一权威 schema**，对齐引擎源码
> （`scripts/ddr_engine/` 的 `blocks.py` / `spec.py` / `transforms.py` / `render.py`）。
> 各模块 `reference/<module>.md` 只定义「**该模块输出哪些 block、每个 block 取哪些字段**」，
> 不再重复 displayType 的 JSON 形态——形态一律查本文件。
>
> **谁该读本文件**：正常情况下子 agent 写 builder **用不到**——SKILL.md §7 的 DSL 词汇表
> 已封装好（`ddr.table(...)` / `ddr.group(...)` / 声明式 `{"t":"table",...}`），照各模块「字段映射」一节写即可。
> 仅当：① 调试引擎产出的 block JSON、② 遇到 DSL 未覆盖的高级嵌套块、③ 人类维护引擎时，才翻本文。
>
> **冲突处理**：本文与 `style_render.md §2.3`、与各模块正文的旧示例不一致时，**以本文为准**
> （本文按引擎源码逐字段核对过；旧文档有把字段写在顶层、把 `groups` 写成 `children` 等历史错误）。

---

## 〇、统一信封（所有 block 都是这个形状）

引擎渲染单个 block 时，只认这一个外层结构（`render.render_block` → 按 `displayType` 分发）：

```json
{
  "blockKey": "块标识（模块内唯一，排序/日志/匹配用，不渲染成可见文字）",
  "label": "块标题（中文，渲染成蓝色圆点小标题；sectionHeading 渲染成蓝竖条；detail 容器可省略）",
  "displayType": "决定 value 形态与渲染方式，见下方各类型",
  "value": "块内容；类型由 displayType 决定（见下）。sectionHeading 无 value 字段"
}
```

**铁律**：除 `blockKey` / `label` / `displayType` 外，**一切类型专属字段都装在 `value` 里**，不放顶层。
（唯一例外是 `sectionHeading`——它没有 `value`，只有 `label`。其余 15 种的全部专属字段，
包括 detail 容器的 `customerName`/`crdntlsCode`/`childBlocks`，都在 `value` 内。）

**未知 displayType**：`render_block` 返回空串（该 block 不渲染、不报错）。所以 displayType 名必须严格对上引擎 `_RENDERERS` 的键。

一个模块 = 一个 block 数组 `[{...}, {...}, ...]`，由 `build_from_spec` 产出、`render_blocks` 拼接。

---

## 一、常用类型（DSL 已封装，模块绝大多数 block 是这几种）

### 1.1 `direct` — 单字段键值对

产出：`ddr.direct(key, label, value, fmt)` ／ 声明式 `{"t":"direct", "key":.., "label":..}`
／ group 子字段默认即 direct。

```json
{ "blockKey": "customerName", "label": "客户名称", "displayType": "direct", "value": "丹阳龙江钢铁有限公司" }
```

| value | 类型 | 说明 |
| ----- | ---- | ---- |
| `value` | string | 已格式化好的展示值；空值传 `—`（引擎 `direct()` 对 None 自动填 `EMPTY`＝`—`） |

### 1.2 `person` — 人员（与 direct 同渲染）

产出：group 字段加 `person` flag（`FieldSpec.display="person"`）。引擎 `render_direct` 同时服务 person，
**只渲染 `value` 字符串、忽略工号**——所以 person 的 value 就是一个姓名字符串，与 direct 无异。

```json
{ "blockKey": "managerName", "label": "项目经理", "displayType": "person", "value": "蒋忠宇" }
```

> ⚠️ 旧文档（style_render §2.3）把 person 写成顶层 `name`/`workNo` 字段——**那是错的，引擎不读**。
> 工号本就不展示，L1 只传姓名进 `value`。

### 1.3 `longText` — 长文本

产出：`ddr.longtext(key, label, value)` ／ 声明式 `{"t":"longText", ...}`。

```json
{ "blockKey": "companyIntro", "label": "企业介绍", "displayType": "longText", "value": "完整文本……（保留换行，不截断）" }
```

| value | 类型 | 说明 |
| ----- | ---- | ---- |
| `value` | string | 原文透传，**不做格式化**（保留换行/Markdown）；None → `""`。空值是否输出由 builder 决定 |

### 1.4 `group` — 分组键值区（多字段栅格）

产出：`ddr.group(key, label, fields, columns, base)` ／ 声明式 `{"t":"group", "fields":[...], "columns":4}`。

```json
{
  "blockKey": "baseInfo",
  "label": "基本信息",
  "displayType": "group",
  "value": {
    "columns": 4,
    "groups": [
      { "blockKey": "customerName", "label": "企业名称", "displayType": "direct", "value": "北京鑫鑫印刷有限公司" },
      { "blockKey": "leasebackExplain", "label": "售后回租原因说明", "displayType": "longText", "value": "……", "fullWidth": true }
    ]
  }
}
```

| value 字段 | 类型 | 说明 |
| ---------- | ---- | ---- |
| `value.columns` | number | 每行列数，默认 `4`（引擎按 1/2/3/4/6 映射栅格宽，其余按 4） |
| `value.groups` | array | 子字段列表；**子项仅支持 `direct` / `person` / `longText`**，结构同 §1.1~1.3 |
| `groups[].fullWidth` | boolean | 可选；`true` 时该子项独占整行（longText 子项引擎自动强制整行） |
| `label` | — | 顶层 `label` 为空时不渲染分组标题（如 base_info 首屏 group 不传 label，标题由大区标题承担） |

> ⚠️ 引擎读的键是 `value.groups`，**不是** `children`。旧文档写 `children` 是错的。

### 1.5 `sectionHeading` — 大区仅标题（蓝竖条）

产出：`ddr.heading(key, label)` ／ 声明式 `{"t":"heading", ...}`。

```json
{ "blockKey": "assetSizeTitle", "label": "资产规模", "displayType": "sectionHeading" }
```

**无 `value` 字段**。只有 `label`。用于模块内分区标题，渲染为左侧 3px 蓝竖条 + 加粗黑字
（区别于 group 的蓝色圆点小标题）。

### 1.6 `table` — 表格（最常用、最复杂）

产出：`ddr.table(key, label, cols, rows, empty_text, show_index, summary, base, path)`
／ 声明式 `{"t":"table", "cols":[...], "path":.., "summary":{...}}`。

```json
{
  "blockKey": "shareholderList",
  "label": "股权结构",
  "displayType": "table",
  "value": {
    "showIndex": true,
    "columns": [
      { "key": "shareholderName", "label": "股东名称", "align": "left" },
      { "key": "shareholderCapitalAmount", "label": "出资额(万元)", "align": "right" }
    ],
    "rows": [
      { "shareholderName": "股东A", "shareholderCapitalAmount": "1,000.00" }
    ],
    "summary": { "index": "合计", "shareholderCapitalAmount": "5,000.00" },
    "emptyText": "暂无股权结构数据"
  }
}
```

| value 字段 | 类型 | 说明 |
| ---------- | ---- | ---- |
| `value.showIndex` | boolean | 是否自动加序号列（默认 `true`）；合计行序号位由引擎填「合计」 |
| `value.columns` | array | 列定义，见下表「列对象」 |
| `value.rows` | array | 数据行；每行是 `{列key: 已格式化值}`。空 `[]` → 渲染 `emptyText` |
| `value.rows[].detail` | object | 可选；**行内详情栅格**，见下方「行内 detail」。合计行不传 |
| `value.summary` | object | 合计行（可选）；`index` 键是序号位文案。无合计时不传 |
| `value.emptyText` | string | `rows` 为空时占位文案，默认「暂无数据」 |

**行内 detail（`rows[].detail`）**：某行需要在其下方追加一个全宽详情栅格时（如租赁物明细每条展开
设备详情），给该行加 `detail` 字段。引擎 `render._render_detail_row` 把它渲染成跨全表宽的一行栅格：

```json
"detail": {
  "columns": 5,
  "children": [
    { "label": "租赁物名称", "value": "测试11" },
    { "label": "品牌名称", "value": "海德堡" }
  ]
}
```

| detail 字段 | 说明 |
| ----------- | ---- |
| `detail.columns` | 每行列数（缺省按 children 数量）；引擎按 1/2/3/4/6 映射栅格宽 |
| `detail.children[]` | direct 形态的键值对 `{label, value}`（不含 blockKey/displayType，引擎只读 label+value） |

> ⚠️ 没有 `rows[]._summary` 这种字段——引擎只认独立的 `value.summary` 对象当合计行。
> 旧 revenue 文档里的 `_summary` 标记是幽灵字段，引擎不读。

**列对象**（`columns[]` 元素，由 `Column.to_spec()` 产出）：

| 列字段 | 类型 | 说明 |
| ------ | ---- | ---- |
| `key` | string | 对应 `rows`/`summary` 里的字段名 |
| `label` | string | 表头中文 |
| `align` | string | `left`（默认）/ `center` / `right` |
| `stackSpan` | boolean | 可选；仅叠行宽表（列数 > 8）有效：该列不参与两两配对，单独占一物理列且 `rowspan="2"` |
| `mergeSame` | boolean | 可选；连续相同非空值做 `rowspan` 合并（叠行宽表仅对 stackSpan 列生效） |
| `subKey` | string | 可选；同单元格副文案字段名（渲染为主值下方一行，如「征信查询日期」） |
| `cellType` | string | 可选；`roleTag`（值为 string[]，渲染多标签）/ `highlight`（橙色高亮） |
| `children` | array | 可选；**两级表头**的父列：父列只输出 `{label, children}`（无 key/align），子列结构同上 |

**单元格值可为信封**（高亮/角色标签）：`rows` 里某格的值可以是字符串，或
`{ "value": "11.00", "cellType": "highlight" }`——引擎 `render._cell_inline` 解包后再渲染，
**禁止**对对象直接 `String()`（会泄漏成 `{'value':...}` repr，check_html 第 5 项哨兵会拦截）。

**列数与布局**（引擎按 `columns.length` 自动判定，L1 不传 layout）：≤8 标准单行表；>8 叠行宽表
（2 行表头 + 每条数据 2 行，见 style_render §5.5.1）。两级表头（任一列有 children）走专门的复杂表渲染。

### 1.7 关于 `empty`

引擎 `_RENDERERS` **没有** `empty` 这个 displayType——直接产出 `displayType:"empty"` 的 block 不会渲染（返回空串）。
DSL 的 `empty` 关键字（`ddr` 无对应 helper；声明式 `{"t":"empty", ...}`）实际产出的是一个
**列与行都为空的 `table` block**（走 `emptyText` 占位）。需要「暂无XX」占位时，用空 table，不要用 displayType=empty。

---

## 二、高级 / 嵌套类型（部分有 DSL helper，部分是引擎预留）

### 2.1 `measureList` — 担保措施卡片列表

产出：`ddr.measure(key, label, measure_list, empty_text)` ／ 声明式 `{"t":"measure", ...}`
（两者都调 `transforms.measure_value`）。用于 credit_enhancement / implementation_plan。

```json
{
  "blockKey": "creditEnhancementMeasureList",
  "label": "担保措施",
  "displayType": "measureList",
  "value": {
    "emptyText": "暂无增信措施",
    "items": [
      {
        "guaranteeMethod": "抵押担保",
        "guaranteeTone": "mortgage",
        "customerName": "杨洪卫",
        "relationship": "法定代表人非实控人",
        "crdntlsType": "居民身份证",
        "documentCode": "522424197510101230",
        "attrs": [ { "label": "抵押物类别", "value": "其他" } ],
        "collateral": { "label": "担保物", "showIndex": true, "columns": [], "rows": [], "emptyText": "暂无数据" }
      }
    ]
  }
}
```

| value.items[] 字段 | 说明 |
| ------------------ | ---- |
| `guaranteeMethod` | 担保方式文案（标签文字） |
| `guaranteeTone` | `guarantee`(蓝) / `mortgage` / `pledge` / `default`，决定标签色 |
| `customerName` / `crdntlsType` / `documentCode` | 客户名称 / 证件类型 / 证件号 |
| `relationship` | 可选；关系标签（如「实控人父母」），空则不渲染 |
| `attrs` | 可选；**仅 mortgage/pledge** 输出，抵押/质押属性行 `{label,value}[]` |
| `collateral` | 可选；担保物子表，`collateralList` 非空时输出，结构同 table 的 value（label/showIndex/columns/rows/emptyText） |

### 2.2 `litigationCards` — 司法诉讼卡片

产出：`ddr.litigation(key, label, node)` ／ 声明式 `{"t":"litigation", ...}`（调 `transforms.litigation_value`）。
用于 lessee_base_info / related_enterprise / credit_enhancement。

```json
{
  "blockKey": "judicialLitigationInfo",
  "label": "司法诉讼信息",
  "displayType": "litigationCards",
  "value": {
    "updateTime": "2026-06-02 09:53:30",
    "cards": [
      { "caseType": "被执行人", "caseNum": 80, "tone": "highRisk" },
      { "caseType": "民事案件", "caseNum": 105, "tone": "common" }
    ],
    "emptyText": "客户暂无司法诉讼数据"
  }
}
```

| value 字段 | 说明 |
| ---------- | ---- |
| `value.updateTime` | 可选；标题右侧「司法诉讼数据更新时间：{time}」，空则不渲染该行 |
| `value.cards[]` | 引擎已排好序（先 highRisk 后 common）、已过滤 `caseNum<=0` |
| `cards[].caseType` / `caseNum` / `tone` | 卡片文案 / 右上角数量 / `highRisk`(红渐变) · `common`(蓝渐变) |
| `value.emptyText` | `cards` 为空时占位，默认「客户暂无司法诉讼数据」 |

> ⚠️ `updateTime`/`cards`/`emptyText` 都在 `value` 里。旧文档把它们写在 block 顶层是错的。

### 2.3 `associateCompanySynopsis` — 关联企业概要卡片列表

产出：`ddr.synopsis(key, synopsis_list)` ／ 声明式 `{"t":"synopsis", ...}`（调 `transforms.synopsis_items`）。
用于 related_enterprise。**无 label**（概要列表不带小标题）。

```json
{
  "blockKey": "associatedCompanySynopsisList",
  "displayType": "associateCompanySynopsis",
  "value": {
    "items": [
      { "guarantorTag": "非担保人", "guarantorTone": "nonGuarantor", "customerName": "北京鑫鑫印刷有限公司", "crdntlsCode": "911101147921218971" }
    ]
  }
}
```

| value.items[] 字段 | 说明 |
| ------------------ | ---- |
| `guarantorTag` | `isGuarantor==='是'` → 「担保人」，否则「非担保人」（**仅概要卡片**有担保人标签） |
| `guarantorTone` | `guarantor`(蓝平行四边形) / `nonGuarantor`(黄平行四边形) |
| `customerName` / `crdntlsCode` | 企业名称 / 统一社会信用代码 |

### 2.4 `associateCompanyDetail` / `guaranteePersonDetail` / `guaranteeCompanyDetail` — 嵌套详情容器

产出：`ddr.detail(key, dt, child_blocks, label, name, code)`——`dt` 传这三个 displayType 之一。
三种共用同一个渲染器 `render_detail`，结构完全一致，只是语义/标题来源不同。

```json
{
  "blockKey": "company_C120240098896",
  "displayType": "associateCompanyDetail",
  "value": {
    "customerName": "北京鑫鑫印刷有限公司",
    "crdntlsCode": "911101147921218971",
    "childBlocks": [
      { "blockKey": "baseInfo", "label": "基本信息", "displayType": "group", "value": { "columns": 4, "groups": [] } },
      { "blockKey": "shareholderList", "label": "股权结构", "displayType": "table", "value": { "showIndex": true, "columns": [], "rows": [], "emptyText": "暂无股权结构数据" } },
      { "blockKey": "judicialLitigationInfo", "label": "司法诉讼信息", "displayType": "litigationCards", "value": { "cards": [], "emptyText": "客户暂无司法诉讼数据" } }
    ]
  }
}
```

| value 字段 | 说明 |
| ---------- | ---- |
| `value.customerName` | 详情头部主体名（关联企业取企业名；担保详情可由顶层 `label` 承担，见下） |
| `value.crdntlsCode` | 可选；详情头部统一社会信用代码 |
| `value.childBlocks[]` | 子 block 数组，**每个子 block 又是完整信封**（递归用 `render_block` 渲染），按业务顺序排列 |

> 头部标题来源：`render_detail` 优先取 `value.customerName`，为空时回退顶层 `label`。
> 担保详情（guarantee*Detail）常用顶层 `label`（如「担保自然人 - 杨洪卫」）当标题、不传 customerName。
> childBlocks 的常见组合：基本信息(group) → 主营业务(longText) → 股权结构(table) → 实控人介绍(longText) → 司法诉讼(litigationCards) → 司法诉讼说明(longText)。

### 2.5 引擎预留类型（当前无模块使用，DSL 未封装）

以下 4 种 `render.py` 已实现渲染器，但当前 9 个模块都没用到、DSL 也没封装 helper。
列出 schema 备查（将来新增财报类模块或需要标签面板时直接照此手搓 dict）：

**`analysisList`** — AI 分析结果列表（`render_analysis_list`）：
```json
{ "blockKey": "judicial_analysis", "label": "项目司法分析", "displayType": "analysisList",
  "value": { "emptyText": "暂无分析结果",
    "items": [ { "customerName": "肖令权", "conclusion": "## 综合评分\n\n- **评分**：低风险" } ] } }
```
`items[].conclusion` 是 Markdown 原文，引擎转 HTML（见 style_render §5.8.1）；`customerName` 空则跳过标题行。

**`labelPanel`** — 标签卡片面板（`render_label_panel`）：
```json
{ "blockKey": "riskPanel", "displayType": "labelPanel",
  "value": { "panels": [ { "tone": "warning", "label": "风险提示", "items": ["存在欠税", "近一年被责令整改"] } ] } }
```
`panels[].tone` ∈ `warning`(默认) / `negative`；`items[]` 是字符串列表。

**`fsSubjectHeader`** — 财报科目表头（`render_fs_header`）：
```json
{ "blockKey": "fsHead", "displayType": "fsSubjectHeader",
  "value": { "title": "资产负债表", "dataSource": "企业财务报表" } }
```
引擎自动给 `dataSource` 加「数据来源：」前缀（已带前缀则不重复）。

**`financialStatementTable`** — 财报表（`render_fs_table`，期间为动态列）：
```json
{ "blockKey": "balanceSheet", "label": "资产负债表", "displayType": "financialStatementTable",
  "value": {
    "unit": "单位：万元",
    "periods": [ { "period": "2024-12", "dataType": "年报" }, { "period": "2023-12", "dataType": "年报" } ],
    "rows": [ { "accountName": "资产总计", "rowLevel": 1, "values": { "2024-12": "1,000.00", "2023-12": "900.00" } } ],
    "emptyText": "暂无财报数据" } }
```
`rows[].rowLevel` ∈ 1/2/3（决定行样式层级，默认 3）；`rows[].values` 是 `{period: 值}`，按 periods 顺序取列。

---

## 三、速查：displayType → DSL helper → 渲染器

| displayType | DSL helper / 声明式 t | 渲染器 | value 顶层关键字段 |
| ----------- | -------------------- | ------ | ------------------ |
| `direct` | `ddr.direct` / `direct` | render_direct | (value 是字符串) |
| `person` | group 字段 `person` flag | render_direct | (value 是字符串) |
| `longText` | `ddr.longtext` / `longText` | render_long_text | (value 是字符串) |
| `group` | `ddr.group` / `group` | render_group | `columns`, `groups[]` |
| `sectionHeading` | `ddr.heading` / `heading` | render_section_heading | (无 value) |
| `table` | `ddr.table` / `table` | render_table | `showIndex`, `columns[]`, `rows[]`, `summary`, `emptyText` |
| `measureList` | `ddr.measure` / `measure` | render_measure_list | `items[]`, `emptyText` |
| `litigationCards` | `ddr.litigation` / `litigation` | render_litigation_cards | `cards[]`, `updateTime`, `emptyText` |
| `associateCompanySynopsis` | `ddr.synopsis` / `synopsis` | render_synopsis | `items[]` |
| `associateCompanyDetail` | `ddr.detail(key,"associateCompanyDetail",...)` | render_detail | `customerName`, `crdntlsCode`, `childBlocks[]` |
| `guaranteePersonDetail` | `ddr.detail(key,"guaranteePersonDetail",...)` | render_detail | 同上 |
| `guaranteeCompanyDetail` | `ddr.detail(key,"guaranteeCompanyDetail",...)` | render_detail | 同上 |
| `analysisList` | （未封装，手搓 dict） | render_analysis_list | `items[]`, `emptyText` |
| `labelPanel` | （未封装，手搓 dict） | render_label_panel | `panels[]` |
| `fsSubjectHeader` | （未封装，手搓 dict） | render_fs_header | `title`, `dataSource` |
| `financialStatementTable` | （未封装，手搓 dict） | render_fs_table | `periods[]`, `rows[]`, `unit`, `emptyText` |

> 维护提醒：本表须与 `render.py` 的 `_RENDERERS` 字典保持同步。引擎新增 displayType 时，
> 在此补一行 + 补对应 schema 小节；模块文件**不需要**改（它们只引用类型名，不内联 schema）。
