"""经营数据分析 builder（函数式：含透视/动态列/分组/合计/复杂表头）。

区块顺序：主体列表 → 资产规模 → 生产经营分析 → 流水核验 → 现金流测算。
"""

MODULE_INDEX = 8
MODULE_KEY = "revenue_analysis"
MODULE_TITLE = "经营数据分析"
SOURCE = "cppRevenueAnalysis"


def build_blocks(s, ddr):
    blocks = []

    # ---------- 1. 主体列表 ----------
    blocks.append(ddr.table(
        "subjectInfoList", "主体列表",
        ["subjectName,主体名称",
         "customerRole,主体角色,roleTag"],
        s.get("subjectInfoList") or [],
        show_index=True, empty_text="暂无主体数据"))

    # ---------- 资产规模大区 ----------
    blocks.append(ddr.heading("assetSizeTitle", "资产规模"))
    asset = s.get("assetSize") or {}

    # 2. 厂房情况（叠行宽表）
    blocks.append(ddr.table(
        "factoryList", "厂房情况",
        ["subjectName,主体名称,stack,merge",
         "customerRole,主体角色,roleTag,stack,merge",
         "factoryType,厂房类型",
         "factoryArea,厂房面积(平方米)",
         "factoryRent,厂房年租金(万)",
         "leaseEndDate,租赁到期日",
         "haveLoan,当前是否有欠租",
         "landArea,土地面积(平方米)",
         "landValue,土地价值(万)",
         "address,所在位置",
         "haveDocument,是否有不动产权证",
         "landMortgaged,土地厂房是否抵押"],
        asset.get("factoryList") or [],
        show_index=True, empty_text="暂无厂房数据"))

    # 3. 厂房情况说明
    if not ddr.blank(asset.get("factoryDesc")):
        blocks.append(ddr.longtext("factoryDesc", "厂房情况说明", asset.get("factoryDesc")))

    # 4. 主要设备情况
    blocks.append(ddr.table(
        "mainEquipmentList", "主要设备情况",
        ["subjectName,主体名称",
         "customerRole,主体角色,roleTag",
         "eqpDesc,核心设备(品牌、型号)",
         "equipmentType,新设备/二手设备",
         "eqpNum,数量(台)",
         "prchsDate,购置时间",
         "oriVal,原值(元),money,right",
         "mrtgFlag,是否被抵押",
         "yearAvgPrintgNum,年均印数",
         "valtn,估值(万)",
         "remark,备注"],
        asset.get("mainEquipmentList") or [],
        show_index=True, empty_text="暂无数据"))

    # 5. 现场生产情况
    blocks.append(ddr.table(
        "productionSituationList", "现场生产情况",
        ["subjectName,主体名称",
         "customerRole,主体角色,roleTag",
         "sitanDesc,情况说明"],
        asset.get("productionSituationList") or [],
        show_index=True, empty_text="暂无数据"))

    # 6. 库存情况说明（按 customerNo 分组 + 合计行）
    inv_rows = []
    inv_list = asset.get("inventorySituationList") or []
    inv_groups = {}
    for r in inv_list:
        inv_groups.setdefault(r.get("customerNo"), []).append(r)
    for cno, items in inv_groups.items():
        amt_sum = 0.0
        has_amt = False
        for it in items:
            inv_rows.append({
                "subjectName": it.get("subjectName"),
                "customerRole": it.get("customerRole"),
                "invtrsDesc": it.get("invtrsDesc"),
                "invtrsAmt": it.get("invtrsAmt"),
            })
            v = it.get("invtrsAmt")
            if not ddr.blank(v):
                try:
                    amt_sum += float(v)
                    has_amt = True
                except (TypeError, ValueError):
                    pass
        first = items[0] if items else {}
        inv_rows.append({
            "subjectName": first.get("subjectName"),
            "customerRole": first.get("customerRole"),
            "invtrsDesc": "合计(万)",
            "invtrsAmt": round(amt_sum, 2) if has_amt else None,
            "_summary": True,
        })
    blocks.append(ddr.table(
        "inventorySituationList", "库存情况说明",
        ["subjectName,主体名称,merge",
         "customerRole,主体角色,roleTag,merge",
         "invtrsDesc,存货明细",
         "invtrsAmt,金额(万),money,right"],
        inv_rows,
        show_index=True, empty_text="暂无数据"))

    # ---------- 生产经营分析大区 ----------
    blocks.append(ddr.heading("proAndOperationTitle", "生产经营分析"))
    pro = s.get("proAndOperationAnalysis") or {}

    # 7. 生产性收入占比
    blocks.append(ddr.direct(
        "productiveIncomeRatio", "生产性收入占比营业收入(%)",
        pro.get("productiveIncomeRatio")))

    # 8. 营业收入分析（按 serialNumber 升序取 timeInterval 作动态年份列）
    oil = pro.get("operatingIncomeAnalysisList") or []
    intervals = []
    seen_int = set()
    for r in sorted(oil, key=lambda x: (x.get("serialNumber") or 0)):
        ti = r.get("timeInterval")
        if ti and ti not in seen_int:
            seen_int.add(ti)
            intervals.append(ti)
    # 按 customerNo 分组，每组 2 行
    op_groups = {}
    for r in oil:
        op_groups.setdefault(r.get("customerNo"), []).append(r)
    op_rows = []
    for cno, items in op_groups.items():
        first = items[0] if items else {}
        by_ti = {it.get("timeInterval"): it for it in items}
        row1 = {"subjectName": first.get("subjectName"),
                "customerRole": first.get("customerRole"),
                "type": "可核实收入(万)(剔除关联交易)"}
        row2 = {"subjectName": first.get("subjectName"),
                "customerRole": first.get("customerRole"),
                "type": "纳税申报收入(万)"}
        for ti in intervals:
            it = by_ti.get(ti) or {}
            row1[ti] = it.get("aprvIncome")
            row2[ti] = it.get("payTaxDclrIncome")
        op_rows.append(row1)
        op_rows.append(row2)
    # 底部汇总行（L1 加总 aprvIncome）
    sum_row = {"subjectName": None, "customerRole": None,
               "type": "可核实收入合计(万)(剔除关联交易)", "_summary": True}
    for ti in intervals:
        tot = 0.0
        has = False
        for r in oil:
            if r.get("timeInterval") == ti:
                v = r.get("aprvIncome")
                if not ddr.blank(v):
                    try:
                        tot += float(v)
                        has = True
                    except (TypeError, ValueError):
                        pass
        sum_row[ti] = round(tot, 2) if has else None
    op_rows.append(sum_row)
    op_cols = ["subjectName,主体名称,merge",
               "customerRole,主体角色,roleTag,merge",
               "type,类型"]
    for ti in intervals:
        op_cols.append(f"{ti},{ti},right")
    blocks.append(ddr.table(
        "operatingIncomeAnalysis", "营业收入分析",
        op_cols, op_rows, show_index=False, empty_text="暂无数据"))

    # 9. 营业收入分析说明
    if not ddr.blank(pro.get("operatingIncomeDesc")):
        blocks.append(ddr.longtext("operatingIncomeDesc", "营业收入分析说明",
                                   pro.get("operatingIncomeDesc")))

    # 10. 开票系统中前五大客户（复杂表：两级表头）
    itf = pro.get("invoiceTopFiveCustomerList") or []
    # 收集全部年度并倒序
    years = []
    seen_y = set()
    for subj in itf:
        for tp in subj.get("timePeriodList") or []:
            y = tp.get("timeInterval")
            if y and y not in seen_y:
                seen_y.add(y)
                years.append(y)
    years = sorted(years, reverse=True)
    # 构造 rows：按 customerNo 分组
    itf_rows = []
    for subj in itf:
        tp_map = {tp.get("timeInterval"): tp for tp in subj.get("timePeriodList") or []}
        # 找该主体最大客户行数（任一年度）
        max_len = 0
        for tp in subj.get("timePeriodList") or []:
            n = len(tp.get("customerItemDTOList") or [])
            if n > max_len:
                max_len = n
        # 客户行
        for i in range(max_len):
            row = {"subjectName": subj.get("customerName"),
                   "customerRole": subj.get("customerRole")}
            for y in years:
                tp = tp_map.get(y) or {}
                items = sorted(tp.get("customerItemDTOList") or [],
                               key=lambda x: (x.get("sortCustomer") or 0))
                it = items[i] if i < len(items) else {}
                row[f"customerName_{y}"] = it.get("customerName")
                row[f"salesAmount_{y}"] = it.get("salesAmount")
                row[f"settlementCycle_{y}"] = it.get("settlementCycle")
                row[f"source_{y}"] = it.get("source")
            itf_rows.append(row)
        # 该主体合计行
        sum_row2 = {"subjectName": subj.get("customerName"),
                    "customerRole": subj.get("customerRole"), "_summary": True}
        for y in years:
            tp = tp_map.get(y) or {}
            items = tp.get("customerItemDTOList") or []
            tot = 0.0
            has = False
            for it in items:
                v = it.get("salesAmount")
                if not ddr.blank(v):
                    try:
                        tot += float(v)
                        has = True
                    except (TypeError, ValueError):
                        pass
            sum_row2[f"customerName_{y}"] = "合计(万)"
            sum_row2[f"salesAmount_{y}"] = round(tot, 2) if has else None
            sum_row2[f"settlementCycle_{y}"] = None
            sum_row2[f"source_{y}"] = None
        itf_rows.append(sum_row2)
    # 构造两级表头
    itf_cols = ["subjectName,主体名称,merge",
                "customerRole,主体角色,roleTag,merge"]
    for y in years:
        itf_cols.append({
            "label": f"{y}年",
            "children": [
                {"key": f"customerName_{y}", "label": "客户名称"},
                {"key": f"salesAmount_{y}", "label": "开票销售额(万)", "align": "right", "fmt": "money"},
                {"key": f"settlementCycle_{y}", "label": "结算周期"},
                {"key": f"source_{y}", "label": "来源"},
            ],
        })
    blocks.append(ddr.table(
        "invoiceTopFiveCustomerList", "开票系统中前五大客户",
        itf_cols, itf_rows, show_index=False, empty_text="暂无数据"))

    # 11. 电费（按 timeInterval 升序动态月列 + 均值列）
    efl = pro.get("electricFeeInfoList") or []
    efl_intervals = []
    seen_e = set()
    for r in sorted(efl, key=lambda x: (x.get("serialNumber") or 0)):
        ti = r.get("timeInterval")
        if ti and ti not in seen_e:
            seen_e.add(ti)
            efl_intervals.append(ti)
    efl_groups = {}
    for r in efl:
        efl_groups.setdefault(r.get("customerNo"), []).append(r)
    efl_rows = []
    for cno, items in efl_groups.items():
        first = items[0] if items else {}
        by_ti = {it.get("timeInterval"): it for it in items}
        row = {"subjectName": first.get("customerName"),
               "customerRole": first.get("customerRole"),
               "type": "电费(万)"}
        vals = []
        for ti in efl_intervals:
            v = (by_ti.get(ti) or {}).get("elecFee")
            row[ti] = v
            if not ddr.blank(v):
                try:
                    vals.append(float(v))
                except (TypeError, ValueError):
                    pass
        row["avg"] = round(sum(vals) / len(vals), 2) if vals else None
        efl_rows.append(row)
    efl_cols = ["subjectName,主体名称,merge",
                "customerRole,主体角色,roleTag,merge",
                "type,类型"]
    for ti in efl_intervals:
        efl_cols.append(f"{ti},{ti},right")
    efl_cols.append("avg,均值,right")
    blocks.append(ddr.table(
        "electricFeeInfoList", "电费",
        efl_cols, efl_rows, show_index=False, empty_text="暂无数据"))

    # ---------- 流水核验大区 ----------
    blocks.append(ddr.heading("bankFlowVerificationTitle", "流水核验"))
    bfv = pro.get("bankFlowVerificationList") or []
    bfv_intervals = []
    seen_b = set()
    for r in sorted(bfv, key=lambda x: (x.get("serialNumber") or 0)):
        ti = r.get("timeInterval")
        if ti and ti not in seen_b:
            seen_b.add(ti)
            bfv_intervals.append(ti)
    bfv_groups = {}
    for r in bfv:
        bfv_groups.setdefault(r.get("customerNo"), []).append(r)
    bfv_rows = []
    for cno, items in bfv_groups.items():
        first = items[0] if items else {}
        by_ti = {it.get("timeInterval"): it for it in items}
        type_defs = [
            ("流水流入(万)(剔除关联交易)", "bankInflowAmt"),
            ("流水流出(万)(剔除关联交易)", "bankOutflowAmt"),
            ("银行承兑(万)(剔除关联交易)", "bankAcptcAmt"),
        ]
        for idx, (tlabel, fkey) in enumerate(type_defs):
            row = {"subjectName": first.get("customerName"),
                   "customerRole": first.get("customerRole"),
                   "type": tlabel}
            tot = 0.0
            has = False
            for ti in bfv_intervals:
                it = by_ti.get(ti) or {}
                v = it.get(fkey)
                # 高亮：仅流水流入行，bankInflowAmtFromJz 有值且 ≠ bankInflowAmt
                if fkey == "bankInflowAmt":
                    jz = it.get("bankInflowAmtFromJz")
                    if not ddr.blank(jz) and not ddr.blank(v) and str(jz) != str(v):
                        row[f"_hl_{ti}"] = True
                row[ti] = v
                if not ddr.blank(v):
                    try:
                        tot += float(v)
                        has = True
                    except (TypeError, ValueError):
                        pass
            row["total"] = round(tot, 2) if has else None
            # 日均余额：仅该主体首行出值
            row["dayAvgBal"] = first.get("dayAvgBal") if idx == 0 else None
            bfv_rows.append(row)
    # 底部汇总：流水及承兑合计（L1 加总 bankInflowAmt + bankAcptcAmt）
    bsum = {"subjectName": None, "customerRole": None,
            "type": "流水及承兑合计(万)(剔除关联交易)", "_summary": True}
    for ti in bfv_intervals:
        tot = 0.0
        has = False
        for r in bfv:
            if r.get("timeInterval") == ti:
                for k in ("bankInflowAmt", "bankAcptcAmt"):
                    v = r.get(k)
                    if not ddr.blank(v):
                        try:
                            tot += float(v)
                            has = True
                        except (TypeError, ValueError):
                            pass
        bsum[ti] = round(tot, 2) if has else None
    bsum["total"] = None
    bsum["dayAvgBal"] = None
    bfv_rows.append(bsum)
    bfv_cols = ["subjectName,主体名称,stack,merge",
                "customerRole,主体角色,roleTag,stack,merge",
                "type,类型,stack"]
    for ti in bfv_intervals:
        bfv_cols.append(f"{ti},{ti},right")
    bfv_cols.append("total,合计,right")
    bfv_cols.append("dayAvgBal,日均余额,merge,right")
    blocks.append(ddr.table(
        "bankFlowVerificationList", "流水核验",
        bfv_cols, bfv_rows, show_index=False, empty_text="暂无流水核验数据"))

    # 12. 流水核验说明
    if not ddr.blank(pro.get("bankFlowVerificationDesc")):
        blocks.append(ddr.longtext("bankFlowVerificationDesc", "流水核验说明",
                                   pro.get("bankFlowVerificationDesc")))

    # ---------- 现金流测算大区 ----------
    blocks.append(ddr.heading("cashFlowCalculationTitle", "现金流测算"))
    cf = s.get("cashFlowCalculation") or {}
    ydl = sorted(cf.get("yearDataList") or [], key=lambda x: (x.get("yearTag") or ""))
    remark = cf.get("cashFlowRemark") or {}
    subjects = [
        ("生产经营收入", "prdctnOrderIncome", "prdctnOrderIncomeDesc"),
        ("其他收入", "otherIncome", "otherIncomeDesc"),
        ("收入合计", "incomeTtl", "incomeTtlDesc"),
        ("原材料成本", "oriMatrlCost", "oriMatrlCostDesc"),
        ("外发加工", "otsrcMake", "otsrcMakeDesc"),
        ("人工成本", "laborCost", "laborCostDesc"),
        ("水电费", "waterElecFee", "waterElecFeeDesc"),
        ("房租", "houseRent", "houseRentDesc"),
        ("其他费用", "otherFee", "otherFeeDesc"),
        ("管理费", "mgtFee", "mgtFeeDesc"),
        ("银行利息", "bankInt", "bankIntDesc"),
        ("融资租赁还款", "flRepayAmt", "flRepayAmtDesc"),
        ("支出合计", "otherExpnsTtl", "otherExpnsTtlDesc"),
        ("税前结余", "befTaxBal", "befTaxBalDesc"),
        ("项目还款金额", "projectRepayAmt", "projectRepayAmtDesc"),
    ]
    cf_rows = []
    for label, fkey, rkey in subjects:
        row = {"subject": label, "remark": remark.get(rkey)}
        for yd in ydl:
            row[yd.get("yearTag")] = yd.get(fkey)
        cf_rows.append(row)
    cf_cols = ["subject,科目"]
    for yd in ydl:
        yt = yd.get("yearTag")
        cf_cols.append(f"{yt},{yt},money,right")
    cf_cols.append("remark,备注")
    blocks.append(ddr.table(
        "cashFlowCalculation", "现金流测算",
        cf_cols, cf_rows, show_index=False, empty_text="暂无数据"))

    return blocks
