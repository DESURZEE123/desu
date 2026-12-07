"""增信措施 builder（函数式：担保人/担保企业需要逐个展开）。"""

MODULE_INDEX = 7
MODULE_KEY = "credit_enhancement"
MODULE_TITLE = "增信措施"
SOURCE = "creditEnhancementMeasure"


def build_blocks(s, ddr):
    blocks = [
        ddr.heading("creditEnhancementTitle", "增信措施"),
        ddr.measure(
            "creditEnhancementMeasureList",
            "担保措施",
            (s.get("creditEnhancementMeasureInfo") or {}).get("creditEnhancementMeasureList") or [],
            empty_text="暂无增信措施",
        ),
    ]

    person_list = s.get("guaranteePersonList") or []
    if person_list:
        blocks.append(ddr.heading("guaranteePersonTitle", "担保人信息"))

    for p in person_list:
        no = p.get("customerNo")
        name = p.get("customerName")
        base_info = ddr.group(
            "baseInfo",
            "基本信息",
            [
                "姓名,customerName",
                "证件类型,crdntlsType",
                "证件代码,documentCode",
                "与承租人关系,relationship",
                "与承租人关系说明,relationshipDesc",
                {"label": "名下资产、市值与抵押情况", "path": "assetDesc", "flag": "full"},
            ],
            columns=4,
            base=p,
        )
        estate = ddr.table(
            "guaranteeEstateInfoList",
            "担保人房产信息",
            [
                "propertyAddress,房产地址",
                "ifLoan,是否贷款",
                "assessedValue,估值(万),money,right",
                "residualValue,扣本残值(万),money,right",
            ],
            p.get("guaranteeEstateInfoList") or [],
            empty_text="暂无房产数据",
        )
        children = [base_info, estate]

        jli = p.get("judicialLitigationInfo") or {}
        children.append(ddr.litigation("judicialLitigationInfo", "司法诉讼信息", jli))
        desc = jli.get("judicialLitigationInfoDesc")
        if not ddr.blank(desc):
            children.append(ddr.longtext("judicialLitigationInfoDesc", "司法诉讼信息说明", desc))

        blocks.append(
            ddr.detail(
                f"guaranteePerson_{no}",
                "guaranteePersonDetail",
                children,
                name=name,
            )
        )

    for c in s.get("guaranteeCompanyList") or []:
        no = c.get("customerNo")
        cpi = c.get("companyPublicInfo") or {}
        bi = cpi.get("baseInfo") or {}
        name = bi.get("customerName") or c.get("customerName")

        base_info = ddr.group(
            "baseInfo",
            "基本信息",
            [
                "企业名称,customerName",
                "统一社会信用代码,crdntlsCode",
                "法定代表人,legalRepresentativeCustomerName",
                "实际控制人,actControlsName",
                "成立时间,estblshDate",
                "注册资本(万元),rgstrdCapital,money",
                {"label": "行业小类", "path": "pkIndustrySortLittle.name"},
                "从业人数,employeeNum",
                {"label": "注册地址", "path": "rgstrdAddress", "flag": "full"},
            ],
            columns=4,
            base=bi,
        )

        shareholder_total = cpi.get("shareholderTotal") or {}
        shareholder = ddr.table(
            "shareholderList",
            "股权结构",
            [
                "shareholderName,股东名称",
                "shareholderCapitalAmount,出资额(万元),money,right",
                "holdStockRatio,占比(%)",
            ],
            cpi.get("shareholderList") or [],
            empty_text="暂无股权结构数据",
            summary={
                "shareholderCapitalAmount": shareholder_total.get("shareholderCapitalAmount"),
                "holdStockRatio": shareholder_total.get("holdStockRatio"),
            } if shareholder_total else None,
        )

        children = [base_info, shareholder]

        ctrl = cpi.get("controllerIntroduction")
        if not ddr.blank(ctrl):
            children.append(ddr.longtext("controllerIntroduction", "实控人及股东情况介绍", ctrl))

        jli = cpi.get("judicialLitigationInfo") or {}
        children.append(ddr.litigation("judicialLitigationInfo", "司法诉讼信息", jli))
        desc = jli.get("judicialLitigationInfoDesc")
        if not ddr.blank(desc):
            children.append(ddr.longtext("judicialLitigationInfoDesc", "司法诉讼信息说明", desc))

        blocks.append(
            ddr.detail(
                f"guaranteeCompany_{no}",
                "guaranteeCompanyDetail",
                children,
                name=name,
            )
        )

    return blocks
