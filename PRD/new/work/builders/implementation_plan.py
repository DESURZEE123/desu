"""实施方案（implementation_plan）builder。

结构：1 个 riskSummary（group，顶栏指标行）+ N×7 个报价子块
（quoteTitle/loanInfo/paymentTermList/rentPlanSummary/rentPlanDetail/
depositPlan/otherPlan/creditEnhancement），按 advertisingInfoList 顺序展开。

增信措施取值按 00_overview.md 校正表优先级链：
  ① embodiment.creditEnhancementMeasureInfo.creditEnhancementMeasureList
  ② creditEnhancementMeasure.creditEnhancementMeasureInfo.creditEnhancementMeasureList
（input.json 无 commonCreditEnhancementMeasure 根，跳过该层。）
"""

MODULE_INDEX = 3
MODULE_KEY = "implementation_plan"
MODULE_TITLE = "实施方案"
SOURCE = "embodiment"


# ---------- 列定义 ----------

_PAYMENT_COLS = [
    "number,期数展示",
    "paymentMethod,付款方式",
    "ifInnerDeduct,是否内扣",
    "plannedLaunchDate,计划投放日期",
    "amount,金额(元),money,right",
    "paymentTerm,付款条件",
    "paymentRecipient,付款对象",
]

_RENT_DETAIL_COLS = [
    "leaseTime,期数",
    "eventCategory,事件类别",
    "planDate,计划收取日期",
    "rentAmount,租金(元),money",
    "interestAmount,利息(元),money",
    "principalAmount,本金(元),money",
]

_DEPOSIT_COLS = [
    "leaseTime,期数",
    "eventName,事件类别",
    "planDate,还款日期",
    "amount,应收金额(元),money",
]

_OTHER_COLS = [
    "leaseTime,期数",
    "type,还款类型",
    "planDate,还款日期",
    "amount,金额(元),money",
]

# 投放信息 group 字段（label,path[,fmt]）
_LOAN_INFO_FIELDS = [
    "投放金额(元),advertisingAmount,money",
    "租金总额(元),totalRent,money",
    "首付款金额(元),downPaymentRent,money",
    "贴息金额(元),interestSubsidy,money",
    "保证金金额(元),marginRent,money",
    "名义货价(元),nominalPrice,money",
    "综合收益率(%),comprehensiveYield",
    "内部收益率(%),internalYield",
    "租金分配IRR(%),rentDistribution",
    "报价利率(%),quotationRate",
    "租赁期限(月),leasingTerm",
    "租赁方式,leaseMethod",
    "是否起租调整,isStartLease",
    "先付后付标识,paymentOrder",
    "投放日期,advertisingDate",
    "银票收益率(%),referenceRate.contIrrBanknote",
    "是否调息,isAdjustingInterest",
]

_RISK_FIELDS = [
    "预测风险敞口(元),riskExposure,money",
    "预测风险敞口/设备原值(%),rate",
    "承租人累计风险敞口(元),lesseeAggregateRiskExposure,money",
    "承租人及关联方累计风险敞口(元),aggregateRiskExposure,money",
]

_RENT_SUMMARY_FIELDS = [
    "租金总额(元),rentTotalAmount,money",
    "本金总额(元),principalTotalAmount,money",
    "利息总额(元),interestTotalAmount,money",
]


def _pick_credit_list(ddr, quot_name):
    """按优先级链取当前报价对应的增信措施列表。"""
    # ① embodiment.creditEnhancementMeasureInfo.creditEnhancementMeasureList
    first = ddr.get("embodiment.creditEnhancementMeasureInfo.creditEnhancementMeasureList") or []
    if first:
        # 若带 quotName 字段则按报价过滤；否则整表适用
        if quot_name:
            matched = [m for m in first if m.get("quotName") in (None, "", quot_name)]
            if matched:
                return matched
        return first
    # ② creditEnhancementMeasure.creditEnhancementMeasureInfo.creditEnhancementMeasureList
    second = ddr.get("creditEnhancementMeasure.creditEnhancementMeasureInfo.creditEnhancementMeasureList") or []
    if quot_name:
        matched = [m for m in second if m.get("quotName") in (None, "", quot_name)]
        if matched:
            return matched
    return second


def build_blocks(s, ddr):
    blocks = [
        # 1. 风险敞口汇总（顶栏指标行，无 label）
        ddr.group("riskSummary", None, _RISK_FIELDS, columns=4, base=s),
    ]

    ads = s.get("advertisingInfoList") or []
    if not ads:
        blocks.append({
            "blockKey": "advertisingEmpty",
            "label": "报价方案",
            "displayType": "empty",
            "value": {"emptyText": "暂无关联报价"},
        })
        return blocks

    for i, ad in enumerate(ads):
        quot_name = ad.get("quotName") or "—"
        # 2. 报价标题（sectionHeading，蓝竖条）
        blocks.append({
            "blockKey": f"quoteTitle_{i}",
            "label": quot_name,
            "displayType": "sectionHeading",
        })
        # 3. 投放信息
        blocks.append(
            ddr.group(f"loanInfo_{i}", "投放信息", _LOAN_INFO_FIELDS, columns=4, base=ad)
        )
        # 4. 付款条件及笔数
        blocks.append(
            ddr.table(
                f"paymentTermList_{i}", "付款条件及笔数", _PAYMENT_COLS,
                ad.get("paymentTermList") or [],
                empty_text="暂无付款条件", show_index=True,
            )
        )
        # 5. 租金计划表 · 汇总
        rent_plan = ad.get("rentPlan") or {}
        blocks.append(
            ddr.group(f"rentPlanSummary_{i}", "租金计划表",
                      _RENT_SUMMARY_FIELDS, columns=3, base=rent_plan)
        )
        # 6. 租金计划表 · 明细
        blocks.append(
            ddr.table(
                f"rentPlanDetail_{i}", "租金计划明细", _RENT_DETAIL_COLS,
                rent_plan.get("rentPlanDetailList") or [],
                empty_text="暂无租金计划", show_index=False,
            )
        )
        # 7. 保证金计划
        deposit_plan = ad.get("depositPlan") or {}
        blocks.append(
            ddr.table(
                f"depositPlan_{i}", "保证金计划", _DEPOSIT_COLS,
                deposit_plan.get("depositPlanDetailList") or [],
                empty_text="暂无保证金计划", show_index=False,
            )
        )
        # 8. 其他收支计划
        other_plan = ad.get("otherPlan") or {}
        blocks.append(
            ddr.table(
                f"otherPlan_{i}", "其他收支计划", _OTHER_COLS,
                other_plan.get("otherPlanDetailList") or [],
                empty_text="暂无其他收支计划", show_index=False,
            )
        )
        # 9. 增信措施（measureList，引擎内部已完成 guaranteeTone/attrs/collateral 转换）
        measure_list = _pick_credit_list(ddr, ad.get("quotName"))
        blocks.append(
            ddr.measure(f"creditEnhancement_{i}", "增信措施",
                        measure_list, empty_text="暂无增信措施")
        )

    return blocks
