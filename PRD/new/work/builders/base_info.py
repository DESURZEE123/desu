"""项目基本信息 builder（函数式：含条件字段与多个动态行表）。"""

MODULE_INDEX = 2
MODULE_KEY = "base_info"
MODULE_TITLE = "项目基本信息"
SOURCE = "projectBaseInfo"


def build_blocks(s, ddr):
    blocks = []

    # 1. 首屏字段 group（不传 label）
    fields = [
        {"label": "客户名称", "path": "customerName"},
        {"label": "项目金额(元)", "path": "projectAmount", "fmt": "money"},
        {"label": "项目类型", "path": "projectType"},
    ]
    # 条件字段：仅当 projectType = 印续租 时插入「对应老合同」
    if s.get("projectType") == "印续租":
        old_list = s.get("oldContInfoList") or []
        names = [c.get("oldContName") for c in old_list if isinstance(c, dict) and c.get("oldContName")]
        fields.append({"label": "对应老合同", "const": "；".join(names) if names else "—"})
    fields.extend([
        {"label": "业务信息来源", "path": "projectSource"},
        {"label": "租赁方式", "path": "leaseMethod"},
        {"label": "资金用途", "path": "capitalUse"},
        {"label": "售后回租(新设备)原因", "path": "leasebackReason"},
        {"label": "售后回租(新设备)原因说明", "path": "leasebackExplain", "flag": "full"},
        {"label": "投保情况", "path": "insuranceSituation"},
        {"label": "项目经理", "path": "managerName"},
        {"label": "项目协办人", "path": "custHelpName"},
        {"label": "租赁物保险", "path": "leaseInsurance", "flag": "full"},
    ])
    blocks.append(ddr.group("baseInfo", None, fields, columns=4, base=s))

    # 2. 业务来源信息
    blocks.append(ddr.table(
        "projectSourceList", "业务来源信息",
        cols=[
            "infoSourceEntity,信息来源主体(企业/机构名称)",
            "introducerName,具体介绍人姓名",
            "introducerPosition,介绍人职务",
            "infoSourceContactMode,信息来源联系方式",
            "recommendTime,推荐时间",
            "rgstnTime,登记时间",
            "admittanceFlag,是否准入",
            "sgntrCprtnAgmtFlag,是否签署合作协议",
            "projectSourceRltshp,项目来源与项目关系",
        ],
        rows=s.get("projectSourceList") or [],
        empty_text="暂无业务来源信息",
        show_index=True,
    ))

    # 3. 环境与社会风险评估（dict → 固定行序）
    env = s.get("environmentAndSocialRisk") or {}
    env_rows = [
        {"indicator": "拟承租人经营活动是否涉及业务排除清单", "result": env.get("exclusionBusinessResult")},
        {"indicator": "所属行业是否为国家产业政策、行业准入政策限制的行业", "result": env.get("policyRestrictResult")},
        {"indicator": "是否取得主管部门颁发的特定行业的许可经营证明", "result": env.get("operateLicenseResult")},
        {"indicator": "是否存在国家或省级主管部门认定的重大环境、安全生产违法违规行为", "result": env.get("offenceResult")},
        {"indicator": "租赁物是否存在环境和社会风险隐患（易燃易爆物、危险化学品、有毒有害物等）", "result": env.get("hiddenRiskResult")},
        {"indicator": "评估结论（高、中、低）", "result": env.get("assessResult")},
    ]
    blocks.append(ddr.table(
        "environmentAndSocialRisk", "环境与社会风险评估",
        cols=["indicator,指标", "result,结果"],
        rows=env_rows,
        empty_text="暂无评估信息",
        show_index=False,
    ))

    # 4. 工商信息（顶层三开关字段 → 固定行序）
    ic_rows = [
        {"indicator": "是否存在欠税", "result": s.get("isTaxOverdue")},
        {"indicator": "近一年被责令停业整改", "result": s.get("isShutdownRectified1Y")},
        {"indicator": "未取得印刷许可、环评、排污许可等资质（如适企业需要）", "result": s.get("isMissingKeyLicense")},
    ]
    blocks.append(ddr.table(
        "industrialCommercialInfo", "工商信息",
        cols=["indicator,指标", "result,结果"],
        rows=ic_rows,
        empty_text="暂无工商信息",
        show_index=False,
    ))

    # 5. 工商信息说明（恒输出）
    blocks.append(ddr.longtext("industrialCommercialInfoDesc", "工商信息说明",
                               s.get("vuzRegInfoDesc") or "—"))

    # 6. 企业介绍（恒输出）
    blocks.append(ddr.longtext("companyIntro", "企业介绍",
                               s.get("companyIntro") or "—"))

    # 7. 项目介绍（恒输出）
    blocks.append(ddr.longtext("projectDesc", "项目介绍",
                               s.get("projectDesc") or "—"))

    # 8. 负面信息和说明（恒输出）
    blocks.append(ddr.longtext("negativeInfoAndDesc", "负面信息和说明",
                               s.get("negativeInfoAndDesc") or "—"))

    # 9. 考察访谈人员
    site_rows = []
    for item in s.get("siteSituationList") or []:
        workers = item.get("workerList") or []
        names = "、".join(w.get("userName") for w in workers if isinstance(w, dict) and w.get("userName"))
        site_rows.append({
            "workerList": names or "—",
            "signDate": item.get("signDate"),
            "address": item.get("address"),
        })
    blocks.append(ddr.table(
        "siteSituationList", "考察访谈人员",
        cols=["workerList,尽调人员", "signDate,尽调日期", "address,地点"],
        rows=site_rows,
        empty_text="暂无现场尽调记录",
        show_index=True,
    ))

    # 10. 项目基本情况（恒输出）
    blocks.append(ddr.longtext("companyBaseInfo", "项目基本情况",
                               s.get("companyBaseInfo") or "—"))

    return blocks
