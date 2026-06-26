# 原油综合看板接口清单与实测结果

实测时间：2026-06-25，当前网络环境：Windows / PowerShell / curl。  
调研来源：

- `Cheng-Huang/oil-market-dashboard`
- `oil-dashboard/oil-dashboard`

本文把接口分为两大类：

- 基本面数据：用于判断真实供需、库存、产量、需求、价格、期限结构、资金/代理指标。
- 消息面数据：用于解释市场情绪、事件、地缘风险、预测市场、白名单信息流。

状态说明：

- 可用：本机实测 HTTP 200 且返回有效内容。
- 需免费 Key：端点可达，但没有 key 时返回认证错误；需要后续配置 key。
- 当前不可用：本机实测超时、500、403 或被限流。
- 非官方/不稳定：可用但不是稳定官方 API，需要缓存和 fallback。
- 收费/受限：接口本身或代理服务要求付费/升级。

## 一、基本面数据接口

### 1. EIA Open Data API

用途：美国库存、产量、炼厂、需求、价格、STEO 全球供需、EIA International 分国原油产量。  
接口模板：

```text
https://api.eia.gov/v2/seriesid/{series_id}?api_key={EIA_API_KEY}&start={YYYY-MM-DD}
```

鉴权：需要免费申请 `EIA_API_KEY`。  
实测：

| 测试项 | URL 示例 | 实测结果 |
|---|---|---|
| EIA 周度库存 | `PET.WCESTUS1.W` | 403，返回 `API_KEY_MISSING`，端点可达，需免费 Key |
| EIA International | `INTL.57-1-SAU-TBPD.M` | 403，返回 `API_KEY_MISSING`，端点可达，需免费 Key |
| EIA STEO | `STEO.PAPR_WORLD.M` | 使用伪 Key 返回 `API_KEY_INVALID`，端点可达，需免费 Key |

推荐纳入 P0。无 key 时不能作为自动 ETL 使用。

#### EIA 周度 series

| 标准字段 | Series ID | 含义 | 单位 | 数据性质 |
|---|---|---|---|---|
| `us_crude_commercial_stocks` | `PET.WCESTUS1.W` | 美国商业原油库存 | 千桶 | 官方事实 |
| `cushing_stocks` | `PET.W_EPC0_SAX_YCUOK_MBBL.W` | 库欣库存 | 千桶 | 官方事实 |
| `us_gasoline_stocks` | `PET.WGTSTUS1.W` | 美国汽油库存 | 千桶 | 官方事实 |
| `us_distillate_stocks` | `PET.WDISTUS1.W` | 美国馏分油库存 | 千桶 | 官方事实 |
| `us_spr` | `PET.WCSSTUS1.W` | 美国战略石油储备 | 千桶 | 官方事实 |
| `us_crude_production` | `PET.WCRFPUS2.W` | 美国原油产量 | 千桶/日 | 官方事实 |
| `us_refinery_utilization` | `PET.WPULEUS3.W` | 美国炼厂开工率 | % | 官方事实 |
| `us_gasoline_product_supplied` | `PET.WGFUPUS2.W` | 汽油表观需求 | 千桶/日 | 官方估算 |
| `us_distillate_product_supplied` | `PET.WDIUPUS2.W` | 馏分油表观需求 | 千桶/日 | 官方估算 |
| `us_crude_net_imports` | `PET.WCRNTUS2.W` | 美国原油净进口 | 千桶/日 | 官方事实 |

#### EIA 日度价格 series

| 标准字段 | Series ID | 含义 | 单位 | 数据性质 |
|---|---|---|---|---|
| `wti_spot_eia` | `PET.RWTC.D` | WTI 现货 | 美元/桶 | 官方事实 |
| `brent_spot_eia` | `PET.RBRTE.D` | Brent 现货 | 美元/桶 | 官方事实 |
| `gasoline_spot_nyharbor_eia` | `PET.EER_EPMRU_PF4_RGC_DPG.D` | NY Harbor 汽油现货 | 美元/加仑 | 官方事实 |

#### EIA STEO series

| 标准字段 | Series ID | 含义 | 单位 | 数据性质 |
|---|---|---|---|---|
| `world_liquids_supply` | `STEO.PAPR_WORLD.M` | 全球液体燃料产量 | 百万桶/日 | 官方估计/预测 |
| `world_liquids_demand` | `STEO.PATC_WORLD.M` | 全球液体燃料消费 | 百万桶/日 | 官方估计/预测 |
| `opec_liquids_supply` | `STEO.PAPR_OPEC.M` | OPEC 液体燃料产量 | 百万桶/日 | 官方估计/预测 |
| `non_opec_liquids_supply` | `STEO.PAPR_NONOPEC.M` | 非 OPEC 液体燃料产量 | 百万桶/日 | 官方估计/预测 |
| `us_liquids_supply_monthly` | `STEO.PAPR_US.M` | 美国液体燃料产量 | 百万桶/日 | 官方估计/预测 |
| `us_liquids_demand_monthly` | `STEO.PATC_US.M` | 美国液体燃料消费 | 百万桶/日 | 官方估计/预测 |
| `oecd_demand` | `STEO.PATC_OECD.M` | OECD 消费 | 百万桶/日 | 官方估计/预测 |
| `non_oecd_demand` | `STEO.PATC_NON_OECD.M` | 非 OECD 消费 | 百万桶/日 | 官方估计/预测 |
| `oecd_europe_demand` | `STEO.PATC_OECD_EUROPE.M` | OECD 欧洲消费 | 百万桶/日 | 官方估计/预测 |
| `us_commercial_stocks_monthly` | `STEO.PASC_US.M` | 美国商业库存月度 | 百万桶 | 官方估计/预测 |
| `us_oil_rigs` | `STEO.CORIPUS.M` | 美国原油钻机数 | 座 | 官方估计/预测 |

注意：STEO 中未来月份是预测，前端必须显式标记 `forecast`。

#### EIA International 分国原油产量

接口模板：

```text
https://api.eia.gov/v2/seriesid/INTL.57-1-{ISO3}-TBPD.M?api_key={EIA_API_KEY}
```

用途：OPEC+、关键非 OPEC 产油国月度原油产量。  
单位：千桶/日，标准化时建议转换为 `mbd`，同时保留 `raw_unit=kb/d`。

重点国家代码：

| 分组 | ISO3 |
|---|---|
| OPEC/OPEC+ | `SAU`, `IRN`, `IRQ`, `ARE`, `KWT`, `VEN`, `DZA`, `NGA`, `LBY`, `AGO`, `RUS`, `KAZ`, `MEX`, `OMN`, `AZE`, `BHR`, `MYS`, `SSD`, `SDN`, `BRN` |
| 关键非 OPEC 供给 | `USA`, `CAN`, `BRA`, `NOR`, `GUY` |
| 需求/炼厂观察 | `CHN`, `IND`, `JPN`, `KOR`, `DEU` |

### 2. FRED API

用途：WTI/Brent 价格、美元指数、实际利率、OVX、裂解价差计算输入。  
接口模板：

```text
https://api.stlouisfed.org/fred/series/observations?series_id={series_id}&api_key={FRED_API_KEY}&file_type=json
```

鉴权：需要免费申请 `FRED_API_KEY`。  
实测：无 key 返回 400，错误为 `Variable api_key is not set`。端点可达，需免费 Key。

| 标准字段 | Series ID | 含义 | 单位/说明 | 数据性质 |
|---|---|---|---|---|
| `wti_spot_fred` | `DCOILWTICO` | WTI 现货 | 美元/桶 | 官方/准官方 |
| `brent_spot_fred` | `DCOILBRENTEU` | Brent 现货 | 美元/桶 | 官方/准官方 |
| `dxy_broad` | `DTWEXBGS` | 广义贸易加权美元指数 | 指数 | 宏观背景 |
| `us_10y_real_rate` | `DFII10` | 10 年期 TIPS 实际利率 | % | 宏观背景 |
| `ovx` | `OVXCLS` | CBOE 原油波动率 | 指数 | 风险/情绪 |
| `gasoline_nyharbor` | `DGASNYH` | NY Harbor 汽油现货 | 美元/加仑 | 裂解价差输入 |
| `heating_oil_nyharbor` | `DHOILNYH` | NY Harbor 取暖油现货 | 美元/加仑 | 裂解价差输入 |

### 3. CFTC Socrata API

用途：WTI 管理基金持仓、净多头、拥挤度。  
接口：

```text
https://publicreporting.cftc.gov/resource/72hh-3qpy.json?$limit=2&cftc_contract_market_code=067651
```

鉴权：无需 Key。  
实测：可用，HTTP 200，返回 JSON。  
数据性质：监管事实数据，但属于资金/持仓，不是供需事实。  
建议：P1，作为资金拥挤度面板。

关键字段：

| 字段 | 含义 |
|---|---|
| `report_date_as_yyyy_mm_dd` | 报告日期 |
| `m_money_positions_long_all` | 管理基金多头 |
| `m_money_positions_short_all` | 管理基金空头 |
| `open_interest_all` | 总持仓 |
| `cftc_contract_market_code` | 合约代码，WTI 为 `067651` |

### 4. Yahoo Finance Chart API

用途：WTI/Brent 实时报价、历史价格、期货合约曲线、油轮股价代理。  
接口模板：

```text
https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range={range}&interval={interval}
```

常用接口：

| 用途 | Symbol 示例 | URL 示例 | 实测结果 |
|---|---|---|---|
| WTI 近月实时 | `CL=F` | `range=1d&interval=1m` | 直连当前环境超时/不稳定；经项目 CF Worker 代理可用 |
| Brent 近月实时 | `BZ=F` | `range=1d&interval=1m` | 直连当前环境返回 429 Too Many Requests |
| WTI 期货具体合约 | `CLQ26.NYM` | `range=5d&interval=1d` | 直连当前环境返回 429 Too Many Requests |
| 油轮股价代理 | `FRO`, `STNG`, `TNK`, `EURN` 等 | 同模板 | 未逐个测；与 chart API 同风险 |

鉴权：无需 Key，但非官方 API。  
实测结论：直连不稳定，不能作为后端唯一来源。必须做缓存、限流、重试，优先通过后端代理统一请求。

项目 Cloudflare Worker 代理实测：

```text
https://oil-proxy.xzregproxy.workers.dev?url={encoded_yahoo_chart_url}
```

结果：可用，HTTP 200，返回 Yahoo chart JSON。  
注意：这是别人项目部署的 Worker，后续项目不应长期依赖，应部署自己的 Worker 或后端代理。

### 5. Yahoo Finance Options API

用途：USO/XLE ETF 期权 P/C Ratio，作为原油情绪代理。  
接口：

```text
https://query2.finance.yahoo.com/v7/finance/options/USO
```

鉴权：无需 Key，非官方 API。  
实测：当前环境直连超时，未拿到有效响应。  
建议：暂不作为 P0；后续可通过 yfinance 或自建代理重试。数据性质必须标为 `sentiment_proxy`。

### 6. IMF PortWatch ArcGIS API

用途：霍尔木兹、曼德、苏伊士、马六甲等咽喉要道每日船舶/油轮通行量。  
接口模板：

```text
https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query?where=portid='{chokepoint_id}'&outFields=date,n_tanker,n_total,capacity_tanker,capacity&returnGeometry=false&f=json&resultRecordCount=2&orderByFields=date desc
```

鉴权：无需 Key。  
实测：可用，HTTP 200，返回 ArcGIS JSON。  
示例结果：`chokepoint6` 返回 `date`, `n_tanker`, `n_total`, `capacity_tanker`, `capacity`。  
数据性质：航运代理，不等于真实原油供应。  
建议：P1/P2，用于供应链风险面板。

| Chokepoint ID | 含义 |
|---|---|
| `chokepoint6` | 霍尔木兹海峡 |
| `chokepoint4` | 曼德海峡 |
| `chokepoint1` | 苏伊士运河 |
| `chokepoint5` | 马六甲海峡 |

### 7. UNCTAD LSCI Bulk Download

用途：航运连通性指数，作为 PortWatch 之外的航运验证数据。  
接口：

```text
https://unctadstat-api.unctad.org/bulkdownload/US.LSCI/US_LSCI
```

鉴权：无需 Key。  
实测：可用，HTTP 200，返回压缩/二进制数据。  
数据性质：航运宏观代理，不是原油供需事实。  
建议：P2，作为交叉验证，不进核心供需判断。

### 8. JODI / UN Data SDMX

用途：JODI Oil 国家自报石油需求/库存/产量数据。  
项目中接口模板：

```text
https://data.un.org/ws/rest/data/JODI,DF_WORLD_OILDATA,1.0/{country}.TOTDEM.CR+CRUDE.KBBL.M?lastNObservations=1&detail=dataonly
```

鉴权：无需 Key。  
实测：

| 测试项 | 结果 |
|---|---|
| `data.un.org/ws/rest/dataflow/JODI/all/latest` | HTTP 500 |
| JODI 小查询 | HTTP 500 |
| UN Data REST 根路径 | HTTP 500 |

结论：当前不可用。JODI 是重要候选数据源，但不要放入第一版 P0 自动管道。后续可改用 JODI 官方 CSV/下载入口或其他 SDMX 客户端重试。

### 9. 项目样例静态 JSON

这些不是外部数据接口，但可用于开发样例与字段参考。

| 文件 | URL | 实测结果 | 用途 |
|---|---|---|---|
| Cheng `meta.json` | `https://raw.githubusercontent.com/Cheng-Huang/oil-market-dashboard/main/data/meta.json` | 可用，HTTP 200 | 数据状态样例 |
| Cheng `futures.json` | `https://raw.githubusercontent.com/Cheng-Huang/oil-market-dashboard/main/data/futures.json` | 可用，HTTP 200 | 期货曲线字段样例 |

## 二、消息面数据接口

### 1. Google News RSS

用途：油市新闻、伊朗/霍尔木兹/制裁/炼厂/油轮事件流。  
接口模板：

```text
https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en
```

项目内 query：

```text
Iran Strait of Hormuz sanctions tanker oil when:14d
Brent OR WTI OR OPEC crude oil when:7d
refinery tanker sanctions oil market when:7d
```

鉴权：无需 Key。  
实测：可用，HTTP 200，返回 XML RSS。  
数据性质：消息面，不是基本面事实。  
建议：P1，作为事件流入口；需要去重、来源提取、发布时间解析、影响评分。

### 2. Polymarket Gamma API

用途：预测市场概率，衡量供给/地缘/需求风险的市场定价。  
接口：

```text
https://gamma-api.polymarket.com/events/keyset?closed=false&limit=8&tag_slug=oil
https://gamma-api.polymarket.com/events?slug={event_slug}
```

鉴权：无需 Key。  
实测：当前环境直连超时；通过项目 CF Worker 代理同样超时。  
数据性质：预测市场/情绪，不是事实数据。  
建议：暂列 P1 候选，但第一版应做 optional；接口失败不能影响基本面看板。

标准字段建议：

| 字段 | 含义 |
|---|---|
| `question` | 市场问题 |
| `yes_probability` | Yes 概率 |
| `volume` | 成交量 |
| `end_date` | 结算日期 |
| `category` | `supply_risk`, `demand_risk`, `geopolitical` |
| `url` | Polymarket 页面 |

### 3. OOTT 白名单推文快照

用途：油市分析师/媒体白名单信息流。  
静态快照：

```text
https://raw.githubusercontent.com/oil-dashboard/oil-dashboard/main/data/oott.json
```

鉴权：无需 Key。  
实测：可用，HTTP 200，返回 JSON 数组。  
数据性质：观点/信息流，不能作为事实数据。

关键字段：

| 字段 | 含义 |
|---|---|
| `id` | 推文 ID |
| `text` | 文本 |
| `createdAt` | 发布时间 |
| `username` | 作者 |
| `url` | 原链接 |
| `photos`, `videos` | 媒体 |
| `engagement` | 互动数 |

### 4. OOTT 信源白名单配置

接口：

```text
https://raw.githubusercontent.com/oil-dashboard/oil-dashboard/main/sources.json
```

鉴权：无需 Key。  
实测：可用，HTTP 200。  
用途：作为后续项目的消息源白名单配置参考。

### 5. Twitter Syndication via Cloudflare Worker

用途：通过 Worker 抓取指定 X/Twitter 账号公开时间线。  
接口：

```text
https://oil-proxy.xzregproxy.workers.dev?twitter={handle}
```

鉴权：无需 Key，但依赖第三方 Worker 和 Twitter Syndication 页面结构。  
实测：可用，`?twitter=JavierBlas` 返回 HTTP 200 JSON。  
数据性质：消息面/观点。  
稳定性：非官方，不应直接长期依赖原项目 Worker。后续应自建 Worker，并接受随时失效的可能。

### 6. TradingView Fallback via Cloudflare Worker

用途：当 Yahoo Finance 不可用时，从 TradingView 页面解析 Brent/WTI 报价。  
接口：

```text
https://oil-proxy.xzregproxy.workers.dev?tvsymbol=brent
https://oil-proxy.xzregproxy.workers.dev?tvsymbol=wti
```

鉴权：无需 Key，但为页面解析。  
实测：`tvsymbol=brent` 可用，HTTP 200，返回：

```json
{
  "kind": "brent",
  "price": 73.1,
  "source": "tradingview",
  "symbol": "TVC:UKOIL"
}
```

数据性质：实时价格 fallback，不是官方结算价。  
建议：只作为备用行情源，必须标记 `source_tier=page_scrape_fallback`。

### 7. Cloudflare Generic Proxy

用途：解决前端 CORS，代理允许域名。  
接口：

```text
https://oil-proxy.xzregproxy.workers.dev?url={encoded_target_url}
```

项目 Worker 白名单域名：

```text
query1.finance.yahoo.com
finance.yahoo.com
skill.capduck.com
news.google.com
gamma-api.polymarket.com
```

实测：

| 目标 | 结果 |
|---|---|
| Yahoo `CL=F` chart | 可用，HTTP 200，返回 JSON |
| Polymarket keyset | 当前超时 |

建议：后续项目自建 Worker，严格域名白名单，避免开放代理风险。

### 8. 公共 CORS 代理 fallback

这些是 oil-dashboard 前端里的 fallback，不建议生产依赖。

| 接口 | 实测结果 | 结论 |
|---|---|---|
| `https://api.allorigins.win/get?url={encoded_url}` | 当前环境超时 | 不稳定 |
| `https://corsproxy.io/?{encoded_url}` | HTTP 403，提示需要升级 plan | 收费/受限，不建议使用 |
| `https://api.codetabs.com/v1/proxy?quest={encoded_url}` | HTTP 400，参数/服务格式不兼容 | 当前不可用 |

## 三、建议的后续开发取舍

### 第一版必须接入

| 模块 | 接口 | 原因 |
|---|---|---|
| 美国库存/产量/需求 | EIA Open Data | 判断真实供需的基础，需要配置免费 Key |
| 全球供需 | EIA STEO | 全球平衡核心，但必须区分历史/预测 |
| 分国原油产量 | EIA International | OPEC+/关键产油国真实供应 |
| WTI/Brent 价格 | FRED + EIA + Yahoo fallback | 官方日频 + 实时参考 |
| 期货曲线 | Yahoo chart/自建代理 | 观察现货紧张度 |
| 数据质量 | 自建质量层 | 每个数据源必须显示最新日期与滞后 |

### 第一版可选接入

| 模块 | 接口 | 原因 |
|---|---|---|
| CFTC | Socrata | 资金拥挤度有用，但不是供需事实 |
| Google News RSS | Google News | 解释价格波动与地缘消息 |
| OOTT | 静态 JSON/自建 Worker | 信息流有用，但只是观点 |
| PortWatch | ArcGIS | 航运代理，适合地缘危机页面 |

### 暂缓或仅实验性接入

| 模块 | 原因 |
|---|---|
| JODI UN Data REST | 当前实测 HTTP 500，需另找稳定下载方式 |
| Polymarket Gamma | 当前环境超时，且属于情绪层 |
| Yahoo Options | 当前环境超时，且只是 ETF 情绪代理 |
| 公共 CORS 代理 | 不稳定或收费受限 |
| TradingView 页面解析 | 可备用，但非官方，随页面变化失效 |

## 四、统一数据字段要求

后续任何接口落库/落 JSON，都必须附带以下元数据：

```json
{
  "series_id": "eia.us_crude_commercial_stocks.weekly",
  "source": "EIA",
  "source_url": "https://api.eia.gov/v2/seriesid/PET.WCESTUS1.W",
  "source_tier": "official",
  "data_nature": "fact",
  "frequency": "weekly",
  "unit": "kbbl",
  "is_estimate": false,
  "is_forecast": false,
  "is_proxy": false,
  "requires_key": true,
  "access_cost": "free_key",
  "last_tested_at": "2026-06-25",
  "test_status": "requires_key",
  "latest_observation": null,
  "updated_at": null,
  "points": []
}
```

`data_nature` 建议枚举：

```text
fact
official_estimate
forecast
derived
proxy
market_price
positioning
news
opinion
prediction_market
fallback
```

看板上默认只把 `fact`、`official_estimate`、`forecast`、`derived` 纳入“供应真实情况”主视图；`proxy`、`news`、`opinion`、`prediction_market` 必须放在辅助解释层。
