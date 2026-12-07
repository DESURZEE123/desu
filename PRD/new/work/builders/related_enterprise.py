MODULE_INDEX = 6
MODULE_KEY = "related_enterprise"
MODULE_TITLE = "关联企业信息"
SOURCE = "associatedCompanyModule"


def build_blocks(s, ddr):
    synopsis = s.get("associatedCompanySynopsisList") or []
    details = s.get("associatedCompanyList") or []

    blocks = [ddr.synopsis("associatedCompanySynopsisList", synopsis)]

    # 按 synopsisList 顺序，以 customerNo 匹配详情
    detail_by_no = {}
    for d in details:
        no = (d.get("baseInfo") or {}).get("customerNo")
        if no:
            detail_by_no[no] = d

    for syn in synopsis:
        no = syn.get("customerNo")
        c = detail_by_no.get(no)
        if not c:
            continue
        bi = c.get("baseInfo") or {}
        children = [
            ddr.group(
                "baseInfo",
                "基本信息",
                [
                    "企业名称,baseInfo.customerName",
                    "统一社会信用代码,baseInfo.crdntlsCode",
                    "法定代表人,baseInfo.legalRepresentativeCustomerName",
                    "实际控制人,baseInfo.actControlsName",
                    "成立时间,baseInfo.estblshDate",
                    "注册资本(万元),baseInfo.rgstrdCapital,money",
                    "行业小类,baseInfo.pkIndustrySortLittle.name",
                    "从业人数,baseInfo.employeeNum",
                    "注册地址,baseInfo.rgstrdAddress,,full",
                    {"label": "与承租人关系", "const": ddr.join(c.get("relationTypes") or [], sep="、")},
                    "其他关系说明,otherDesc,,full",
                ],
                columns=4,
                base=c,
            ),
        ]
        if not ddr.blank(bi.get("mainBusiness")):
            children.append(ddr.longtext("mainBusiness", "主营业务", bi.get("mainBusiness")))
        children.append(
            ddr.table(
                "shareholderList",
                "股权结构",
                [
                    "shareholderName,股东名称",
                    "shareholderCapitalAmount,出资额(万元),money",
                    "holdStockRatio,占比(%)",
                ],
                c.get("shareholderList") or [],
                empty_text="暂无股权结构数据",
                summary=(
                    {
                        "shareholderName": "=合计",
                        "shareholderCapitalAmount": (c.get("shareholderTotal") or {}).get("shareholderCapitalAmount"),
                        "holdStockRatio": (c.get("shareholderTotal") or {}).get("holdStockRatio"),
                    }
                    if c.get("shareholderTotal")
                    else None
                ),
            )
        )
        if not ddr.blank(c.get("controllerIntroduction")):
            children.append(
                ddr.longtext("controllerIntroduction", "实控人及股东情况介绍", c.get("controllerIntroduction"))
            )
        children.append(ddr.litigation("judicialLitigationInfo", "司法诉讼信息", c.get("judicialLitigationInfo")))
        jl = c.get("judicialLitigationInfo") or {}
        if not ddr.blank(jl.get("judicialLitigationInfoDesc")):
            children.append(
                ddr.longtext("judicialLitigationInfoDesc", "司法诉讼信息说明", jl.get("judicialLitigationInfoDesc"))
            )
        blocks.append(
            ddr.detail(
                f"company_{no}",
                "associateCompanyDetail",
                children,
                name=bi.get("customerName"),
                code=bi.get("crdntlsCode"),
            )
        )

    return blocks
