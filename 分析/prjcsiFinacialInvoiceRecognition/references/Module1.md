## 交叉分析Module1详细要求

### 数据总体规范
1. 复用校验：复用已解析结果前核验主体、报表口径、覆盖期间、字段完整性和单位，不满足则重新解析。
2. 数据质量：逐源记录主体、覆盖期间、缺失、重复、单位及异常，缺口必须进入质量记录。
3. 输出范围：固定输出口径与数据质量、财报整理结果、税票整理结果；后续模块只引用本模块结果。
4. 格式：金额统一人民币元，两位小数并千分位；万元字段先乘10,000换算为元。

### 财报数据
1. 取数：通过汇总数据查询接口`prjc-查询财报数据`获取；formType 0=资产负债表、1=利润表，date（6位期间）+period 定期期间，口径取 singleDetailMap（单体）或 mergeDetailMap（合并）。
2. 科目匹配：subjectUid 由模板动态分配，禁止硬编码；按 template.formList[].subjectList[].subjectName 匹配科目后取对应 subjectUid 的 value（元），subjectCode 仅作校验。
3. 取值：value 为 null 记缺失，不以0替代。
4. 整理范围：利润表取营业收入、营业成本、利润总额，资产负债表取应收账款、存货；期间取两个完整年度年末（如202312、202412）和本年最新截止月份（如202607）。
5. 口径记录：报表类型、报告期间、合并或单体、原始单位及审计情况；年度分析取完整年度，同比取可比上年同期。
6. 衍生数据：平均存货＝（期初＋期末）÷2，期初取上年末、期末取最新期间；期初或期末缺失时保留原值并标“不可计算”，不得估算。
7. 输出合规：严格按各模块“数据输出”要求的表格、列表、字段与口径输出，不得擅自增加或拓展指标，也不得遗漏已列指标；确需补充的，先在原有结构内说明，不新增未约定栏目。

### 税票数据
根据提供的纳税人识别号依次调用，每个接口只取下列字段，不得用单一汇总接口替代：

|序号|调用工具|索引资源|获取信息|字段|含义与口径|主要用途|
|----|----|----|----|----|----|----|
|1|tnas_queryCompanyInfo|queryCompanyInfo|纳税人信息|taxAmountLy|上年度实缴纳税额，万元，全税种|综合税负率（分子）|
|||||taxAmountLyYoY|上年度实缴纳税额同比|税负趋势判断|
|||||owingTaxCp|当前欠税金额|欠税核查（应为0）|
|||||owingTaxOver1000Num2Y|近两年欠税超1000元次数|欠税频次核查|
|||||creditLevelList.creditLevel|纳税信用等级|纳税信用评级|
|||||creditLevelList.year|信用等级所属年度|核对评级时效|
|2|tnas_queryGeneralInfo|queryGeneralInfo|开票总体信息|totalSaleValidNoteAmountW|销项有效发票总金额，万元|复核年度销项汇总|
|||||totalBuyValidNoteAmountW|进项有效发票总金额，万元|复核年度进项汇总|
|3|tnas_querySaleStatusInfo|querySaleStatusInfo|销售信息|totalSaleNoteInfo.saleTaxAmountW|季度纳税销售额，万元|复核季度申报口径|
|||||saleCustomerAnalyseInfoDTO.saleTop10CustomerN12mInfo.customerName|近12个月前十大客户名称|客户集中度、进销同名比对|
|||||saleCustomerAnalyseInfoDTO.saleTop10CustomerN12mInfo.saleNoteAmountN12m|该客户近12个月开票额|前五大客户占比|
|||||saleCustomerAnalyseInfoDTO.saleTop10CustomerN12mInfo.saleNoteAmountPctN12m|该客户近12个月开票占比|单一客户依赖度|
|||||mainSaleProduct及Top10产品productName|主销商品及Top10产品名称|进销同名比对|
|4|tnas_queryPurchaseInfo|queryPurchaseInfo|采购信息|buyTaxAmountW|季度采购额，万元|复核季度采购口径|
|||||buyCustomerAnalyseInfo.buyTop10CustomerN12mInfo.buyCustomerName|近12个月前十大供应商名称|供应商集中度、进销同名比对|
|||||buyCustomerAnalyseInfo.buyTop10CustomerN12mInfo.buyNoteAmountN12m|该供应商近12个月采购额|前五大供应商占比|
|||||buyCustomerAnalyseInfo.buyTop10CustomerN12mInfo.buyNoteAmountPctN12m|该供应商近12个月采购占比|单一供应商依赖度|
|||||mainBuyProduct及Top10产品productName|主购商品及Top10产品名称|进销同名比对|
|5|tnas_queryInvoiceInfo|queryInvoiceInfo|月度开票信息|monthInvoiceDetailInfo.yearMonth|所属月份，YYYYMM|期间汇总|
|||||monthInvoiceDetailInfo.saleNoteAmount|开票销售额，元|开票占比、季度波动|
|||||monthInvoiceDetailInfo.generalMonthAmount|纳税申报销售额，元|申报收入差异率、税负率分母|
|||||monthInvoiceDetailInfo.buyNoteAmount|采购开票额，元|采购与成本增长率差异|
|||||monthInvoiceDetailInfo.electricCharges|电费|单位能耗收入|

调用与口径说明：按`yearMonth`汇总到年／季／月并保留月份覆盖记录；`totalSaleValidNoteAmountW`、`totalBuyValidNoteAmountW`仅用于复核年度销项、进项汇总，`saleTaxAmountW`、`buyTaxAmountW`仅用于复核季度申报与采购口径，复核口径不得与月度汇总混用。

### 数据输出
按照以下样式输出，不得改变

“第一部分：数据整理

#### 1.1 口径与数据质量
- 客户名称／客户主键（统一社会信用代码）：
- 报表口径（合并／单体）：
- 数据来源及各自实际覆盖期间：
- 比较期间（两个完整年度及本年截止月份）：
- 近12个月起止月份：
- 金额口径（不含税、币种、单位）：
- 主要缺失、异常与限制：

#### 1.2 财报整理结果
表头期间按实际取数替换：完整年度取年末（如202312、202412），本年取最新截止月份（如202607）

|来源|科目名称|时间1|时间2|时间3|
|----|----|----|----|----|
|利润表|营业收入||||
|利润表|营业成本||||
|利润表|利润总额||||
|资产负债表|应收账款||||
|资产负债表|存货||||

#### 1.3 税票整理结果
|来源|字段或明细|统计期间|金额或取值|
|----|----|----|----|
|queryCompanyInfo|上年度实缴纳税额|上年度||
||实缴纳税额同比|上年度||
||当前欠税金额|当前||
||近两年欠税超1000元次数|近两年||
||纳税信用等级|最近年度||
||信用等级所属年度|最近年度||
|queryGeneralInfo|销项有效发票总金额|年度||
||进项有效发票总金额|年度||
|querySaleStatusInfo|季度纳税销售额|季度||
||前十大客户名称|近12个月||
||客户开票额|近12个月||
||客户开票占比|近12个月||
||主销商品及Top10产品|近12个月||
|queryPurchaseInfo|季度采购额|季度||
||前十大供应商名称|近12个月||
||供应商采购额|近12个月||
||供应商采购占比|近12个月||
||主购商品及Top10产品|近12个月||
|queryInvoiceInfo|月份|月度||
||开票销售额|月度||
||纳税申报销售额|月度||
||采购开票额|月度||
||电费|月度||”