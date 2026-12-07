# 租赁物信息（lease_property）builder
# SOURCE 根：lshldModel；A/B 形态按 projectBaseInfo.capitalUse 判定。
# 形态 A（直租/直转回）与 B（回租）的列表列集与详情字段集严格二选一。

MODULE_INDEX = 4
MODULE_KEY = "lease_property"
MODULE_TITLE = "租赁物信息"
SOURCE = "lshldModel"


def _form(ddr):
    """判定形态：A=纯直租/直转回，B=纯回租。"""
    cap = ddr.get("projectBaseInfo.capitalUse") or ""
    if "回租" in cap:
        return "B"
    return "A"


def _yn(v):
    """PUBS0104: 0-是 1-否"""
    if v in (0, "0"):
        return "是"
    if v in (1, "1"):
        return "否"
    return "—"


def _new_old(v):
    """NEW_OLD_IDTFR_CD: 0-新设备 1-二手设备"""
    if v in (0, "0"):
        return "新设备"
    if v in (1, "1"):
        return "二手设备"
    return "—"


def _rate4(v):
    """汇率保留四位小数"""
    if v in (None, ""):
        return "—"
    try:
        return f"{float(v):.4f}"
    except (TypeError, ValueError):
        return str(v)


def _year(v):
    if v in (None, ""):
        return "—"
    return f"{v}年"


def _obj_name(v):
    if isinstance(v, dict):
        return v.get("name") or "—"
    return v if v not in (None, "") else "—"


def _detail_a(item, ddr):
    """A 分支详情：基本信息 / 外贸交易 / 设备新旧情况 / 租赁物评估"""
    ch = [
        ddr.direct("thingName", "租赁物名称", item.get("thingName")),
        ddr.direct("brand", "品牌名称", item.get("brand")),
        ddr.direct("brandCode", "品牌", item.get("brandCode")),
        ddr.direct("model", "型号", item.get("model")),
        ddr.direct("thingNumber", "设备数量", item.get("thingNumber")),
        ddr.direct("isRefMain", "是否主租赁物", _yn(item.get("isRefMain"))),
        ddr.direct("thingType", "租赁物分类", _obj_name(item.get("thingType"))),
        ddr.direct("useAddress", "使用地点", item.get("useAddress")),
        ddr.direct("deliveryAddress", "交货地点", item.get("deliveryAddress")),
        ddr.direct("originalValue", "设备金额(元)", item.get("originalValue"), fmt="money"),
        ddr.direct("consumerName", "供应商名称/外贸公司", item.get("consumerName")),
        ddr.direct("insureBaseAmt", "保险计算基准金额(元)", item.get("insureBaseAmt"), fmt="money"),
        ddr.direct("isForeignTrade", "外贸交易标识", _yn(item.get("isForeignTrade"))),
    ]
    # 外贸交易 4 字段：仅外贸交易时输出
    if item.get("isForeignTrade") in (0, "0"):
        ch.extend([
            ddr.direct("foreignCurrencyAmt", "外币金额", item.get("foreignCurrencyAmt"), fmt="money"),
            ddr.direct("exchangeRate", "汇率", _rate4(item.get("exchangeRate"))),
            ddr.direct("taxRate", "税率", item.get("taxRate")),
            ddr.direct("currency", "币种", _obj_name(item.get("currency"))),
        ])
    ch.append(ddr.direct("isNew", "新旧标识", _new_old(item.get("isNew"))))
    # 出厂日期：仅二手设备时输出
    if item.get("isNew") in (1, "1"):
        ch.append(ddr.direct("factoryDate", "出厂日期", item.get("factoryDate")))
    ch.extend([
        ddr.direct("originPlace", "原产地", item.get("originPlace")),
        ddr.direct("printNum", "印数", item.get("printNum")),
        ddr.direct("nameplateNo", "铭牌号", item.get("nameplateNo")),
        ddr.direct("originalUseAddress", "原始使用地", item.get("originalUseAddress")),
        ddr.direct("ownershipStatus", "租赁物权属状态", item.get("ownershipStatus")),
        ddr.direct("leaseAssetAssessMethod", "租赁物评估方式", item.get("leaseAssetAssessMethod")),
        ddr.direct("leaseAssetAssessDate", "租赁物评估日期", item.get("leaseAssetAssessDate")),
        ddr.direct("assetAssessOrgName", "资产评估机构名称", item.get("assetAssessOrgName")),
    ])
    return {"columns": 5, "children": ch}


def _detail_b(item, ddr):
    """B 分支详情：基本信息 / 设备新旧情况 / 租赁物评估"""
    ori = item.get("originalValue")
    net = item.get("netWorth")
    if isinstance(ori, (int, float)) and isinstance(net, (int, float)):
        dep = ori - net
    else:
        dep = None
    ch = [
        ddr.direct("thingName", "租赁物名称", item.get("thingName")),
        ddr.direct("brand", "品牌名称", item.get("brand")),
        ddr.direct("brandCode", "品牌", item.get("brandCode")),
        ddr.direct("model", "型号", item.get("model")),
        ddr.direct("thingNumber", "设备数量", item.get("thingNumber")),
        ddr.direct("isRefMain", "是否主租赁物", _yn(item.get("isRefMain"))),
        ddr.direct("thingType", "租赁物分类", _obj_name(item.get("thingType"))),
        ddr.direct("useAddress", "使用地点", item.get("useAddress")),
        ddr.direct("invoiceNo", "发票号", item.get("invoiceNo")),
        ddr.direct("invoiceDate", "发票日期", item.get("invoiceDate")),
        ddr.direct("originalValue", "原值(元)", ori, fmt="money"),
        ddr.direct("netWorth", "净值(元)", net, fmt="money"),
        ddr.direct("dprctnAmt", "折价(元)", dep, fmt="money"),
        ddr.direct("zdNo", "租赁物唯一标识码", item.get("zdNo")),
        ddr.direct("insureBaseAmt", "保险计算基准金额(元)", item.get("insureBaseAmt"), fmt="money"),
        ddr.direct("isNew", "新旧标识", _new_old(item.get("isNew"))),
    ]
    if item.get("isNew") in (1, "1"):
        ch.append(ddr.direct("factoryDate", "出厂日期", item.get("factoryDate")))
    ch.extend([
        ddr.direct("originPlace", "原产地", item.get("originPlace")),
        ddr.direct("printNum", "印数", item.get("printNum")),
        ddr.direct("nameplateNo", "铭牌号", item.get("nameplateNo")),
        ddr.direct("originalUseAddress", "原始使用地", item.get("originalUseAddress")),
        ddr.direct("ownershipStatus", "租赁物权属状态", item.get("ownershipStatus")),
        ddr.direct("leaseAssetAssessMethod", "租赁物评估方式", item.get("leaseAssetAssessMethod")),
        ddr.direct("leaseAssetAssessDate", "租赁物评估日期", item.get("leaseAssetAssessDate")),
        ddr.direct("assetAssessOrgName", "资产评估机构名称", item.get("assetAssessOrgName")),
    ])
    return {"columns": 5, "children": ch}


def build_blocks(s, ddr):
    blocks = []
    form = _form(ddr)
    is_a = (form == "A")

    # 1. 监控设备
    blocks.append(ddr.direct("monitorDevice", "监控设备", s.get("monitorDevice")))

    # 2. 租赁物明细 table（含行内 detail）
    if is_a:
        cols = [
            "thingName,租赁物名称,stack",
            "brand,品牌",
            "model,型号",
            "thingNumber,设备数量",
            "factoryDate,出厂日期",
            "isRefMain,是否主租赁物",
            "isNew,新旧标识",
            "originalValue,设备金额(元),money,right",
            "useAddress,使用地点",
        ]
    else:
        cols = [
            "thingName,租赁物名称,stack",
            "brand,品牌",
            "model,型号",
            "thingNumber,设备数量",
            "factoryDate,出厂日期",
            "invoiceNo,发票号",
            "invoiceDate,发票日期",
            "isRefMain,是否主租赁物",
            "isNew,新旧标识",
            "originalValue,原值(元),money,right",
            "netWorth,净值(元),money,right",
            "useAddress,使用地点",
        ]

    rows = []
    for item in s.get("lshldInfoList") or []:
        row = {
            "thingName": item.get("thingName"),
            "brand": item.get("brand"),
            "model": item.get("model"),
            "thingNumber": item.get("thingNumber"),
            "factoryDate": item.get("factoryDate"),
            "isRefMain": _yn(item.get("isRefMain")),
            "isNew": _new_old(item.get("isNew")),
            "originalValue": item.get("originalValue"),
            "useAddress": item.get("useAddress"),
            "detail": _detail_a(item, ddr) if is_a else _detail_b(item, ddr),
        }
        if is_a:
            pass
        else:
            row["invoiceNo"] = item.get("invoiceNo")
            row["invoiceDate"] = item.get("invoiceDate")
            row["netWorth"] = item.get("netWorth")
        rows.append(row)

    summary = {"index": "合计", "originalValue": s.get("lshldPriceTotal")}
    if not is_a:
        summary["netWorth"] = s.get("netWorthTotal")

    blocks.append(ddr.table(
        "lshldInfoList", "租赁物信息", cols, rows,
        empty_text="暂无租赁物数据", show_index=True, summary=summary,
    ))

    # 3. 供应商信息（仅 A 形态）
    if is_a:
        sup_cols = [
            "providerName,供应商名称",
            "accountNo,银行账号",
            "invoiceWay,收票方式",
            "invoiceDays,收票天数",
        ]
        sup_rows = list(s.get("supplierInfoList") or [])
        blocks.append(ddr.table(
            "supplierInfoList", "供应商信息", sup_cols, sup_rows,
            empty_text="暂无数据", show_index=True,
        ))

    # 4. 价值预测（非空才输出）
    fore_list = s.get("lshldValForecasList") or []
    if fore_list:
        fore_rows = [
            {
                "leaseYearNo": _year(x.get("leaseYearNo")),
                "marketForecast": x.get("marketForecast"),
                "remRiskExpo": x.get("remRiskExpo"),
            }
            for x in fore_list
        ]
        fore_cols = [
            "leaseYearNo,年租期",
            "marketForecast,市场概估值(元),money,right",
            "remRiskExpo,剩余风险敞口(元),money,right",
        ]
        blocks.append(ddr.table(
            "lshldValForecasList", "价值预测", fore_cols, fore_rows,
            empty_text="暂无价值预测数据", show_index=False,
        ))

    # 5-9. 说明长文本（有值才输出）
    for key, label in [
        ("lshldOwnershipDesc", "租赁物权属状态说明"),
        ("breakPriceDesc", "是否突破作价及说明"),
        ("lshldUsageDesc", "租赁物使用情况说明"),
        ("lshldSiteDueDiligenceDesc", "租赁物现场尽调情况说明"),
        ("lshldDesc", "租赁物定价说明"),
    ]:
        v = s.get(key)
        if not ddr.blank(v):
            blocks.append(ddr.longtext(key, label, v))

    return blocks
