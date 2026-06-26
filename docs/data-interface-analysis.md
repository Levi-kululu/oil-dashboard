# 原油综合看板数据接口整理

调研对象：

- Cheng-Huang/oil-market-dashboard: https://github.com/Cheng-Huang/oil-market-dashboard
- oil-dashboard/oil-dashboard: https://github.com/oil-dashboard/oil-dashboard

目标：把两个项目的数据接口拆成可复用的数据层，为后续搭建“标准化原油综合看板”建立统一数据契约。核心原则是区分事实数据、预测数据、代理数据、情绪数据，避免把市场情绪误当作真实供应。

## 1. 两个项目的数据架构

### Cheng-Huang/oil-market-dashboard

定位：慢变量基本面看板。

架构：

- Python ETL 定时拉取外部数据。
- 输出静态 JSON 到 `data/`。
- 前端 `web/js/app.js` 并行读取 JSON 并渲染图表。
- 适合沉淀标准化基本面数据仓：价格、库存、产量、需求、供需平衡、OPEC、航运、期货曲线、CFTC、期权、Polymarket。

优点：

- 数据覆盖面很广。
- JSON 文件边界清楚，适合作为我们后续接口原型。
- 有 `meta.json`、`verification.json`、`signals.json`，已经有数据状态与信号层雏形。

主要风险：

- 部分字段是估算或代理，例如全球 SPR、中国 SPR、浮仓经济性、部分 OPEC+ 配额、油轮股价代理。
- OPEC+ 配额存在硬编码。
- STEO 同时包含历史、当前估计和未来预测，必须标记数据性质。
- `signals.json` 是规则引擎输出，不是原始事实。

### oil-dashboard/oil-dashboard

定位：快变量情报流与实时价格看板。

架构：

- 纯前端 `app.js` 每 5 分钟刷新。
- Cloudflare Worker `workers/proxy.js` 代理 Yahoo Finance、Google News、Polymarket、Twitter Syndication、TradingView 页面数据。
- 静态 `data/oott.json` 存储白名单油市账号快照。
- `sources.json` 管理信息源白名单。

优点：

- 实时性强，适合做“市场正在关注什么”的事件流。
- 有缓存、代理、fallback、来源状态展示。
- 对油价实时获取做了较多容错：Yahoo chart、Yahoo quote、TradingView fallback、本地缓存。

主要风险：

- Yahoo Finance、TradingView 页面解析、Twitter Syndication 都不是官方稳定 API。
- Google News RSS 和 Polymarket 是情绪/事件层，不能归入真实供应。
- Cloudflare Worker 允许域名白名单需要严格控制。

## 2. 外部数据接口清单

| 数据域 | 来源 | 项目 | 接口/方式 | 频率 | Key | 数据性质 | 建议级别 |
|---|---|---|---|---|---|---|---|
| WTI/Brent 日度价格 | FRED | Cheng-Huang | `fred/series/observations` | 日度 | 需要 FRED key | 官方价格 | 核心 |
| WTI/Brent EIA 价格 | EIA | Cheng-Huang | `https://api.eia.gov/v2/seriesid/{series_id}` | 日度 | 需要 EIA key | 官方价格 | 核心/校验 |
| WTI/Brent 实时价格 | Yahoo Finance | 两者都有 | `query1.finance.yahoo.com/v8/finance/chart/{symbol}` | 分钟级 | 无 | 市场报价，非官方保证 | 快变量 |
| 期货曲线 | Yahoo Finance/yfinance | Cheng-Huang | `CL{month}.NYM` 合约下载 | 日度 | 无 | 市场数据，免费源 | 核心但需校验 |
| 美国周度库存 | EIA | Cheng-Huang | EIA seriesid | 周度 | 需要 EIA key | 官方库存 | 核心 |
| 美国周度产量/炼厂/净进口 | EIA | Cheng-Huang | EIA seriesid | 周度 | 需要 EIA key | 官方基本面 | 核心 |
| 美国成品油隐含需求 | EIA | Cheng-Huang | EIA seriesid | 周度 | 需要 EIA key | 官方估算 | 核心，标记为 implied |
| 全球供需平衡 | EIA STEO | Cheng-Huang | `STEO.*` seriesid | 月度 | 需要 EIA key | 官方估计/预测 | 核心，需标记 forecast |
| 全球/区域需求 | EIA STEO | Cheng-Huang | `STEO.PATC_*` | 月度 | 需要 EIA key | 官方估计/预测 | 核心 |
| 分国原油产量 | EIA International | Cheng-Huang | `INTL.57-1-{ISO3}-TBPD.M` | 月度滞后 | 需要 EIA key | 官方统计，滞后 | 核心 |
| JODI 需求 | JODI/UN Data | Cheng-Huang | SDMX REST | 月度滞后 | 无 | 国家自报 | 候选核心 |
| CFTC 持仓 | CFTC Socrata | Cheng-Huang | `publicreporting.cftc.gov/resource/72hh-3qpy.json` | 周度 | 无 | 监管数据 | 情绪/资金 |
| 宏观金融 | FRED | Cheng-Huang | DXY、TIPS、OVX | 日度 | 需要 FRED key | 官方/指数 | 背景变量 |
| 裂解价差 | FRED + 计算 | Cheng-Huang | 汽油/取暖油/WTI | 日度 | 需要 FRED key | 衍生计算 | 需求/炼厂代理 |
| 航运咽喉 | IMF PortWatch ArcGIS | Cheng-Huang | ArcGIS REST | 日度 | 无 | 船舶通行代理 | 供应链代理 |
| 油轮股价代理 | Yahoo Finance | Cheng-Huang | yfinance | 日度 | 无 | 代理，不是真实运量 | 辅助 |
| 期权 P/C | Yahoo Finance | Cheng-Huang | yfinance options | 日度 | 无 | ETF 期权代理 | 情绪 |
| Polymarket | Gamma API | 两者都有 | `gamma-api.polymarket.com` | 分钟/日内 | 无 | 预测市场情绪 | 事件/情绪 |
| Google News RSS | Google News | oil-dashboard | RSS search | 5 分钟 | 无 | 新闻事件 | 事件流 |
| OOTT 白名单推文 | 静态 JSON + Twitter Syndication | oil-dashboard | `data/oott.json` / Worker `?twitter=` | 5 分钟/批量 | 无 | 专家/媒体观点 | 事件流 |
| TradingView fallback | TradingView 页面 | oil-dashboard | Worker `?tvsymbol=` 页面解析 | 分钟级 | 无 | fallback 报价 | 备用 |

## 3. Cheng-Huang 关键 series 映射

### EIA 周度

| 标准 key | EIA series | 含义 | 单位 |
|---|---|---|---|
| `us_crude_commercial_stocks` | `PET.WCESTUS1.W` | 美国商业原油库存 | 千桶 |
| `cushing_stocks` | `PET.W_EPC0_SAX_YCUOK_MBBL.W` | 库欣库存 | 千桶 |
| `us_gasoline_stocks` | `PET.WGTSTUS1.W` | 汽油库存 | 千桶 |
| `us_distillate_stocks` | `PET.WDISTUS1.W` | 馏分油库存 | 千桶 |
| `us_spr` | `PET.WCSSTUS1.W` | 美国战略石油储备 | 千桶 |
| `us_crude_production` | `PET.WCRFPUS2.W` | 美国原油产量 | 千桶/日 |
| `us_refinery_utilization` | `PET.WPULEUS3.W` | 美国炼厂开工率 | % |
| `us_gasoline_product_supplied` | `PET.WGFUPUS2.W` | 汽油表观需求 | 千桶/日 |
| `us_distillate_product_supplied` | `PET.WDIUPUS2.W` | 馏分油表观需求 | 千桶/日 |
| `us_crude_net_imports` | `PET.WCRNTUS2.W` | 美国原油净进口 | 千桶/日 |

### EIA/FRED 日度价格

| 标准 key | 来源 | series |
|---|---|---|
| `wti_spot` | EIA | `PET.RWTC.D` |
| `brent_spot` | EIA | `PET.RBRTE.D` |
| `wti_spot` | FRED | `DCOILWTICO` |
| `brent_spot` | FRED | `DCOILBRENTEU` |
| `dxy` | FRED | `DTWEXBGS` |
| `us_10y_real_rate` | FRED | `DFII10` |
| `ovx` | FRED | `OVXCLS` |
| `gasoline_nyharbor` | FRED | `DGASNYH` |
| `heating_oil_nyharbor` | FRED | `DHOILNYH` |

### EIA STEO

| 标准 key | STEO series | 含义 | 单位 |
|---|---|---|---|
| `world_liquids_supply` | `STEO.PAPR_WORLD.M` | 全球液体燃料产量 | 百万桶/日 |
| `world_liquids_demand` | `STEO.PATC_WORLD.M` | 全球液体燃料消费 | 百万桶/日 |
| `opec_liquids_supply` | `STEO.PAPR_OPEC.M` | OPEC 液体燃料产量 | 百万桶/日 |
| `non_opec_liquids_supply` | `STEO.PAPR_NONOPEC.M` | 非 OPEC 液体燃料产量 | 百万桶/日 |
| `us_liquids_supply` | `STEO.PAPR_US.M` | 美国液体燃料产量 | 百万桶/日 |
| `us_liquids_demand` | `STEO.PATC_US.M` | 美国液体燃料消费 | 百万桶/日 |
| `oecd_demand` | `STEO.PATC_OECD.M` | OECD 消费 | 百万桶/日 |
| `non_oecd_demand` | `STEO.PATC_NON_OECD.M` | 非 OECD 消费 | 百万桶/日 |
| `oecd_europe_demand` | `STEO.PATC_OECD_EUROPE.M` | OECD 欧洲消费 | 百万桶/日 |
| `us_commercial_stocks_monthly` | `STEO.PASC_US.M` | 美国商业库存月度 | 百万桶 |
| `us_oil_rigs` | `STEO.CORIPUS.M` | 美国原油钻机数 | 座 |

### EIA International

接口模板：

```text
https://api.eia.gov/v2/seriesid/INTL.57-1-{ISO3}-TBPD.M
```

含义：分国原油产量，千桶/日。后续标准化时统一转换为 `mbd`，保留原始单位字段。

重点国家：

- OPEC/OPEC+：SAU、IRN、IRQ、ARE、KWT、VEN、DZA、NGA、LBY、AGO、RUS、KAZ、MEX、OMN、AZE、BHR、MYS、SSD、SDN、BRN
- 非 OPEC 关键供给：USA、CAN、BRA、NOR、GUY
- 需求/炼厂观察：CHN、IND、JPN、KOR、DEU

## 4. oil-dashboard 实时接口拆解

### 价格

主要接口：

```text
https://query1.finance.yahoo.com/v8/finance/chart/BZ=F?range=1d&interval=1m
https://query1.finance.yahoo.com/v8/finance/chart/CL=F?range=1d&interval=1m
https://query1.finance.yahoo.com/v8/finance/chart/BZ=F?range=5d&interval=5m
https://query1.finance.yahoo.com/v8/finance/chart/CL=F?range=5d&interval=5m
```

fallback：

```text
Cloudflare Worker ?tvsymbol=brent
Cloudflare Worker ?tvsymbol=wti
```

标准输出建议：

```json
{
  "symbol": "CL=F",
  "benchmark": "WTI",
  "price": 68.42,
  "change": -1.25,
  "change_pct": -1.8,
  "timestamp": "2026-06-25T12:00:00Z",
  "source": "yahoo_finance",
  "source_tier": "market_free",
  "latency": "realtime"
}
```

### 新闻与事件

Google News RSS：

```text
https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en
```

项目内 query：

- `Iran Strait of Hormuz sanctions tanker oil when:14d`
- `Brent OR WTI OR OPEC crude oil when:7d`
- `refinery tanker sanctions oil market when:7d`

标准输出建议：

```json
{
  "id": "hash",
  "type": "news",
  "category": "Geo|Market|Refinery|News",
  "title": "...",
  "source": "Reuters",
  "url": "...",
  "published_at": "2026-06-25T08:00:00Z",
  "impact_score": 7,
  "tags": ["iran", "hormuz", "supply_risk"],
  "data_nature": "event"
}
```

### OOTT 白名单

本地快照：

```text
data/oott.json
```

Worker 实时补拉：

```text
?twitter={handle}
```

输出字段：

- `text`
- `createdAt`
- `username`
- `url`
- `photos`
- `videos`
- `engagement`

建议归入 `events/opinion-feed`，不要混入基本面事实数据。

### Polymarket

oil-dashboard 使用：

```text
https://gamma-api.polymarket.com/events/keyset?closed=false&limit=8&tag_slug=oil
```

Cheng-Huang 使用：

```text
https://gamma-api.polymarket.com/events?slug={event_slug}
```

建议统一为：

```json
{
  "market_id": "...",
  "question": "...",
  "yes_probability": 0.42,
  "volume": 12345,
  "end_date": "2026-07-01",
  "url": "...",
  "category": "supply_risk|demand_risk|geopolitical",
  "data_nature": "prediction_market"
}
```

## 5. 推荐的标准化数据分层

### Layer A: 原始事实层 fact

只放官方或直接市场数据，不做观点解释。

- 价格：FRED/EIA/Yahoo realtime
- 美国库存：EIA weekly
- 美国产量、炼厂、净进口：EIA weekly
- 分国原油产量：EIA International
- CFTC：监管持仓
- STEO：要额外标记 estimate/forecast

### Layer B: 派生计算层 derived

由事实数据计算。

- WTI-Brent spread
- M1-M2/M1-M6 spreads
- 全球供需差：`world_supply - world_demand`
- 裂解价差
- 库存同比、环比、5 年季节性分位
- OPEC 配额偏差

### Layer C: 代理观测层 proxy

不能代表真实供应，只做辅助确认。

- IMF PortWatch 航运咽喉通行量
- 油轮股价代理
- ETF 期权 P/C
- Yahoo/TradingView 免费报价 fallback

### Layer D: 事件与情绪层 event/sentiment

帮助解释价格波动，但不能替代供需。

- Google News RSS
- OOTT 白名单推文
- Polymarket 预测市场
- Iran/Hormuz tension score

### Layer E: 信号层 signal

最终前端展示可以有，但必须可追溯到底层数据。

- 库存趋势信号
- 曲线结构信号
- 供需平衡信号
- 需求强弱信号
- 地缘风险信号
- 数据完整性信号

## 6. 建议的统一 API/JSON 契约

后续我们的看板可以先做静态 JSON，再升级为 FastAPI。

### `/api/series`

统一时间序列格式：

```json
{
  "series_id": "eia.us_crude_commercial_stocks.weekly",
  "name": "US Commercial Crude Oil Stocks",
  "category": "inventory",
  "frequency": "weekly",
  "unit": "kbbl",
  "source": "EIA",
  "source_url": "https://api.eia.gov/v2/seriesid/PET.WCESTUS1.W",
  "data_nature": "fact",
  "last_observation": "2026-06-19",
  "updated_at": "2026-06-25T12:00:00Z",
  "points": [
    { "date": "2026-06-19", "value": 420000.0 }
  ]
}
```

### `/api/snapshot`

首页卡片快照：

```json
{
  "as_of": "2026-06-25T12:00:00Z",
  "price": {
    "wti": 68.42,
    "brent": 70.31,
    "brent_wti_spread": 1.89
  },
  "supply": {
    "world_supply_mbd": 104.2,
    "opec_supply_mbd": 32.1,
    "us_crude_production_kbd": 13400
  },
  "inventory": {
    "us_crude_stocks_kbbl": 420000,
    "cushing_kbbl": 25000,
    "spr_kbbl": 370000
  },
  "market_structure": {
    "m1_m2": 0.18,
    "structure": "backwardation"
  },
  "risk": {
    "hormuz_news_score": 6,
    "polymarket_supply_risk_prob": 0.32
  }
}
```

### `/api/events`

统一事件流：

```json
{
  "as_of": "2026-06-25T12:00:00Z",
  "items": [
    {
      "id": "hash",
      "type": "news",
      "title": "...",
      "source": "Google News",
      "url": "...",
      "published_at": "2026-06-25T10:00:00Z",
      "category": "Geo",
      "impact_score": 8,
      "tags": ["iran", "hormuz"],
      "data_nature": "event"
    }
  ]
}
```

### `/api/data-quality`

数据质量是这个看板的关键，建议第一版就做。

```json
{
  "as_of": "2026-06-25T12:00:00Z",
  "sources": [
    {
      "source": "EIA Weekly",
      "status": "ok",
      "latest_observation": "2026-06-19",
      "expected_lag_days": 7,
      "actual_lag_days": 6,
      "coverage": "complete"
    },
    {
      "source": "Yahoo Finance",
      "status": "degraded",
      "latest_observation": "2026-06-25T11:59:00Z",
      "note": "free market data; validate against official settlement"
    }
  ]
}
```

## 7. 合并两个项目的建议

第一阶段只做数据层，不急着做复杂 UI。

1. 采用 Cheng-Huang 的 ETL/JSON 分文件思路，先建立 `data/normalized/*.json`。
2. 引入 oil-dashboard 的实时价格和事件流，但单独放在 `realtime/` 和 `events/`。
3. 所有数据点统一附加元数据：`source`、`source_tier`、`data_nature`、`unit`、`frequency`、`updated_at`、`observation_lag_days`。
4. 所有估算与代理必须在字段上显式标记，不允许只显示成普通指标。
5. 信号层最后做，且每个信号都要返回 `inputs`，能追溯使用了哪些 series。

建议优先实现的数据模块：

| 优先级 | 模块 | 目的 |
|---|---|---|
| P0 | EIA weekly inventory/production/demand | 判断美国真实供需 |
| P0 | EIA STEO world supply/demand | 判断全球平衡，但标记预测 |
| P0 | EIA International country production | 判断 OPEC+/关键产油国产量 |
| P0 | Futures curve | 判断现货紧张度的市场映射 |
| P1 | CFTC positioning | 判断资金拥挤度 |
| P1 | Google News + OOTT | 解释地缘/政策事件 |
| P1 | Polymarket | 市场概率情绪 |
| P2 | JODI | 增强全球实物数据覆盖 |
| P2 | PortWatch/AIS/SAR | 航运与供应链代理 |

## 8. 不建议直接继承的部分

- 不直接继承 Cheng-Huang 的 `signals.json` 结论，先继承其输入数据，信号规则我们重写。
- 不直接使用硬编码 OPEC+ 配额作为事实，需要作为 `assumption` 标记。
- 不把 Polymarket、Google News、OOTT 放进供应数据页，只作为事件/情绪侧栏。
- 不把 Yahoo/TradingView 免费实时价格作为官方结算价，只作为实时参考。
- 不把全球 SPR 估算当作实时库存。

## 9. 下一步工程落点

建议下一步创建以下目录：

```text
data/
  raw/
    eia/
    fred/
    yahoo/
    polymarket/
    news/
  normalized/
    series/
    snapshots/
    events/
  quality/

etl/
  sources/
    eia.py
    fred.py
    yahoo.py
    cftc.py
    polymarket.py
    news.py
  normalize/
    series.py
    metadata.py
  run.py

web/
  ...
```

第一版可先做静态 JSON 看板；当数据契约稳定后，再加 FastAPI。
