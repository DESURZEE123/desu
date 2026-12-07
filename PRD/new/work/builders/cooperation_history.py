"""cooperation_history 合作历史（moduleIndex=1）。

规格来源：reference/cooperation_history.md。
- 数据源：commonCollaborationHistoryModel
- 三个 block：承租人表 / 担保人表 / 合作历史说明（条件输出）
- 两表 emptyText 互相耦合：皆空用「所有客户均无合作历史数据」，否则各自「暂无合作历史数据」
- 合作历史说明：两表任一有数据则输出（空值填「—」），两表皆空则不输出
- summary 强约束：合计来自 leaseAmountTotal / guarantorAmountTotal，
  corpusBalancePledge 对应 total 的 riskExposure，禁止按 rows 求和

因 emptyText / longText 输出依赖两表状态（条件分支），采用函数式 build_blocks(s, ddr)。
"""

MODULE_INDEX = 1
MODULE_KEY = "cooperation_history"
MODULE_TITLE = "合作历史"
SOURCE = "commonCollaborationHistoryModel"


def build_blocks(s, ddr):
    lease_rows = s.get("leaseCollaborationHistoryList") or []
    guar_rows = s.get("guarantorCollaborationHistories") or []
    both_empty = (not lease_rows) and (not guar_rows)
    empty_text = "所有客户均无合作历史数据" if both_empty else "暂无合作历史数据"

    blocks = [
        ddr.table(
            "leaseCollaborationHistoryList",
            "承租人、关联方、担保人作为承租人情况",
            cols=[
                "customerName,客户名称",
                "customerRole,客户角色",
                "leaseMethodFact,租赁方式(实际)",
                "contName,合同名称",
                "irr,内部收益率(%)",
                "cmprhnsvIrr,综合收益率(%)",
                "contCashPledge,合同金额(元),money,right",
                "corpusBalancePledge,剩余本金(元),money,right",
                "curOverdueAmount,当前逾期金额(元),money,right",
                "leaseBeginDate,合同起租日",
                "contEndDate,合同到期日",
                "curOverdueDays,当前逾期天数",
                "historyOverdueDays,历史最大逾期天数",
                "historyOverdueTimes,历史逾期期数",
            ],
            rows=lease_rows,
            show_index=True,
            empty_text=empty_text,
            summary={
                "contCashPledge": "leaseAmountTotal.contCashPledge",
                "corpusBalancePledge": "leaseAmountTotal.riskExposure",
                "curOverdueAmount": "leaseAmountTotal.curOverdueAmount",
            },
        ),
        ddr.table(
            "guarantorCollaborationHistories",
            "承租人、关联方、担保人作为担保人情况",
            cols=[
                "customerName,客户名称",
                "customerRole,客户角色",
                "guaranteeMethod,担保方式",
                "contName,合同名称",
                "irr,内部收益率(%)",
                "cmprhnsvIrr,综合收益率(%)",
                "leaseMethodFact,租赁方式(实际)",
                "contCashPledge,合同金额(元),money,right",
                "corpusBalancePledge,剩余本金(元),money,right",
                "curOverdueAmount,当前逾期金额(元),money,right",
                "leaseBeginDate,合同起租日",
                "contEndDate,合同到期日",
                "curOverdueDays,当前逾期天数",
                "historyOverdueDays,历史最大逾期天数",
                "historyOverdueTimes,历史逾期期数",
            ],
            rows=guar_rows,
            show_index=True,
            empty_text=empty_text,
            summary={
                "contCashPledge": "guarantorAmountTotal.contCashPledge",
                "corpusBalancePledge": "guarantorAmountTotal.riskExposure",
                "curOverdueAmount": "guarantorAmountTotal.curOverdueAmount",
            },
        ),
    ]

    if not both_empty:
        blocks.append(
            ddr.longtext(
                "cooperateHistoryDesc",
                "合作历史说明",
                s.get("cooperateHistoryDesc"),
            )
        )

    return blocks
