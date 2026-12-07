# 承租人基本信息 builder
# SOURCE 为 lesseeBaseInfo；主数据在 companyPublicInfo 下。
# 若 companyPublicInfo 为 null / 缺失 → 整模块不输出（由 build_blocks 判空返回 []）。

MODULE_INDEX = 5
MODULE_KEY = "lessee_base_info"
MODULE_TITLE = "承租人基本信息"
SOURCE = "lesseeBaseInfo"


def build_blocks(s, ddr):
    cpi = (s or {}).get("companyPublicInfo") or None
    if not cpi:
        return []

    blocks = [
        ddr.heading("baseInfoTitle", "基本信息"),
        ddr.group(
            "baseInfo",
            None,
            [
                "企业名称,customerName",
                "统一社会信用代码,crdntlsCode",
                "法定代表人,legalRepresentativeCustomerName",
                "实际控制人,actControlsName",
                "成立时间,estblshDate",
                "注册资本(万元),rgstrdCapital,money",
                {"label": "行业小类", "path": "pkIndustrySortLittle.name"},
                "从业人数,employeeNum",
                {"label": "注册地址", "path": "rgstrdAddress", "full": True},
            ],
            columns=4,
            base=cpi.get("baseInfo") or {},
        ),
        ddr.table(
            "industryLicenseList",
            "行业许可证",
            [
                "specCrdntlsName,证件名称",
                "specCrdntlsCode,编号",
                "expirationDate,期限",
            ],
            cpi.get("industryLicenseList") or [],
            empty_text="暂无行业许可证数据",
            show_index=True,
        ),
    ]

    base_info = cpi.get("baseInfo") or {}
    for key, label in (("mainBusiness", "主营业务"), ("companyEvolution", "公司沿革")):
        v = base_info.get(key)
        if not ddr.blank(v):
            blocks.append(ddr.longtext(key, label, v))

    blocks.append(
        ddr.table(
            "shareholderList",
            "股权结构",
            [
                "shareholderName,股东名称",
                "shareholderCapitalAmount,出资额(万元),money,right",
                "holdStockRatio,占比(%)",
            ],
            cpi.get("shareholderList") or [],
            empty_text="暂无股权结构数据",
            show_index=True,
            summary={
                "shareholderName": "=合计",
                "shareholderCapitalAmount": "shareholderTotal.shareholderCapitalAmount",
                "holdStockRatio": "shareholderTotal.holdStockRatio",
            },
            base=cpi,
        )
    )

    ci_val = cpi.get("controllerIntroduction")
    if not ddr.blank(ci_val):
        blocks.append(ddr.longtext("controllerIntroduction", "实控人及股东情况介绍", ci_val))

    blocks.append(ddr.heading("judicialLitigationTitle", "司法诉讼信息"))
    blocks.append(ddr.litigation("judicialLitigationInfo", None, cpi.get("judicialLitigationInfo")))

    jli = cpi.get("judicialLitigationInfo") or {}
    desc = jli.get("judicialLitigationInfoDesc")
    if not ddr.blank(desc):
        blocks.append(ddr.longtext("judicialLitigationInfoDesc", "司法诉讼信息说明", desc))

    return blocks
