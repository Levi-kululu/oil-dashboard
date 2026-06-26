# 原油库存看板数据接口文档

更新时间：2026-06-26

## 1. 数据流

库存模块采用本地数据仓接口，不让前端直接访问 EIA。

```text
EIA Open Data API
  -> data/raw/eia/*.json
  -> data/normalized/series/*.json
  -> data/normalized/snapshots/inventory.json
  -> web/inventory.html
```

刷新命令：

```powershell
$env:EIA_API_KEY="your-eia-key"
C:\Users\LeVi\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m etl.inventory.run
```

默认不传 `DATA_START_DATE`，即尽量拉取 EIA 可返回的完整历史。EIA 新一期周度库存发布后，重新运行 ETL 即可更新本地数据仓和图表。

## 2. 外部上游接口

基础 URL：

```text
https://api.eia.gov/v2/seriesid/{external_id}?api_key={EIA_API_KEY}
```

可选参数：

```text
start=YYYY-MM-DD
```

若 `DATA_START_DATE` 留空，则不传 `start`，用于全历史镜像。

认证：

```text
EIA_API_KEY
```

失败状态：

| 状态 | 含义 |
|---|---|
| `missing_key` | 未提供 `EIA_API_KEY` |
| `auth_error` | key 无效或认证失败 |
| `degraded` | 限流、超时、网络失败、非认证类 HTTP 错误 |
| `empty` | 接口成功但无可用数据 |
| `ok` | 正常 |

## 3. EIA Series 清单

### 3.1 周度库存事实

| 本地 series_id | EIA external_id | 中文含义 | 频率 | 原始单位 | 数据性质 |
|---|---|---|---|---|---|
| `eia.us_crude_commercial_stocks` | `PET.WCESTUS1.W` | 美国商业原油库存 | weekly | `kbbl` | `fact` |
| `eia.cushing_stocks` | `PET.W_EPC0_SAX_YCUOK_MBBL.W` | 库欣原油库存 | weekly | `kbbl` | `fact` |
| `eia.us_gasoline_stocks` | `PET.WGTSTUS1.W` | 美国汽油库存 | weekly | `kbbl` | `fact` |
| `eia.us_distillate_stocks` | `PET.WDISTUS1.W` | 美国馏分油库存 | weekly | `kbbl` | `fact` |
| `eia.us_spr` | `PET.WCSSTUS1.W` | 美国战略石油储备 | weekly | `kbbl` | `fact` |

### 3.2 周度解释变量

| 本地 series_id | EIA external_id | 中文含义 | 频率 | 原始单位 | 数据性质 |
|---|---|---|---|---|---|
| `eia.us_crude_production` | `PET.WCRFPUS2.W` | 美国原油产量 | weekly | `kbd` | `fact` |
| `eia.us_refinery_utilization` | `PET.WPULEUS3.W` | 美国炼厂开工率 | weekly | `pct` | `fact` |
| `eia.us_crude_net_imports` | `PET.WCRNTUS2.W` | 美国原油净进口 | weekly | `kbd` | `fact` |
| `eia.us_gasoline_product_supplied` | `PET.WGFUPUS2.W` | 美国汽油表观需求 | weekly | `kbd` | `official_estimate` |
| `eia.us_distillate_product_supplied` | `PET.WDIUPUS2.W` | 美国馏分油表观需求 | weekly | `kbd` | `official_estimate` |

### 3.3 STEO 月度背景

| 本地 series_id | EIA external_id | 中文含义 | 频率 | 原始单位 | 数据性质 |
|---|---|---|---|---|---|
| `eia.world_liquids_supply` | `STEO.PAPR_WORLD.M` | 全球液体燃料供给 | monthly | `mbd` | `official_estimate_or_forecast` |
| `eia.world_liquids_demand` | `STEO.PATC_WORLD.M` | 全球液体燃料需求 | monthly | `mbd` | `official_estimate_or_forecast` |
| `eia.opec_liquids_supply` | `STEO.PAPR_OPEC.M` | OPEC 液体燃料供给 | monthly | `mbd` | `official_estimate_or_forecast` |
| `eia.non_opec_liquids_supply` | `STEO.PAPR_NONOPEC.M` | 非 OPEC 液体燃料供给 | monthly | `mbd` | `official_estimate_or_forecast` |
| `eia.us_commercial_stocks_monthly` | `STEO.PASC_US.M` | 美国商业库存月度估算/预测 | monthly | `mbbl` | `official_estimate_or_forecast` |

### 3.4 派生 series

| 本地 series_id | 来源 | 中文含义 | 频率 | 单位 | 数据性质 |
|---|---|---|---|---|---|
| `{库存事实 series_id}.metrics` | EIA 周度库存事实 | 库存指标增强序列 | weekly | 同原 series | `derived` |
| `derived.world_liquids_supply_demand_balance` | `world_liquids_supply - world_liquids_demand` | 全球隐含库存变化 | monthly | `mbd` | `derived` |

## 4. 标准化 Series 接口

路径：

```text
data/normalized/series/{series_id}.json
```

示例：

```text
data/normalized/series/eia.us_crude_commercial_stocks.metrics.json
```

顶层结构：

```json
{
  "series_id": "eia.us_crude_commercial_stocks.metrics",
  "name": "US Commercial Crude Oil Stocks Metrics",
  "category": "inventory",
  "frequency": "weekly",
  "unit": "kbbl",
  "source": "EIA",
  "source_url": "https://api.eia.gov/v2/seriesid/PET.WCESTUS1.W",
  "source_tier": "official",
  "data_nature": "derived",
  "is_estimate": false,
  "is_forecast": false,
  "is_proxy": false,
  "requires_key": true,
  "access_cost": "free_key",
  "latest_observation": "2026-06-19",
  "updated_at": "2026-06-26T04:26:22Z",
  "points": []
}
```

普通 point：

```json
{
  "date": "2026-06-19",
  "value": 412134.0
}
```

库存 metrics point：

```json
{
  "date": "2026-06-19",
  "value": 412134.0,
  "change": -6088.0,
  "change_pct": -1.456,
  "change_4w_avg": -7388.0,
  "yoy_change": -2972.0,
  "yoy_change_pct": -0.716,
  "seasonal_5y_min": 415106.0,
  "seasonal_5y_max": 460696.0,
  "seasonal_5y_avg": 439480.0,
  "seasonal_deviation": -27346.0,
  "seasonal_percentile": 0.0
}
```

STEO point 可包含：

```json
{
  "date": "2027-12",
  "value": 110.880594,
  "is_forecast": true
}
```

## 5. 库存快照接口

路径：

```text
data/normalized/snapshots/inventory.json
```

用途：

- 顶部状态行
- 库存卡片最新值
- 图表 series 路径索引
- 解释变量表

结构：

```json
{
  "as_of": "2026-06-26T04:27:22Z",
  "status": {
    "overall": "ok",
    "counts": {
      "ok": 16
    }
  },
  "latest_eia_week": "2026-06-19",
  "cards": [],
  "context": [],
  "steo": [],
  "chart_series": {
    "commercial_crude": "data/normalized/series/eia.us_crude_commercial_stocks.metrics.json",
    "cushing": "data/normalized/series/eia.cushing_stocks.metrics.json",
    "products": [
      "data/normalized/series/eia.us_gasoline_stocks.metrics.json",
      "data/normalized/series/eia.us_distillate_stocks.metrics.json"
    ],
    "world_balance": "data/normalized/series/derived.world_liquids_supply_demand_balance.json"
  }
}
```

`cards` 当前包含 5 个库存核心指标：

- `eia.us_crude_commercial_stocks.metrics`
- `eia.cushing_stocks.metrics`
- `eia.us_gasoline_stocks.metrics`
- `eia.us_distillate_stocks.metrics`
- `eia.us_spr.metrics`

`context` 当前包含 5 个解释变量：

- `eia.us_crude_production`
- `eia.us_refinery_utilization`
- `eia.us_crude_net_imports`
- `eia.us_gasoline_product_supplied`
- `eia.us_distillate_product_supplied`

`steo` 当前包含 6 个全球背景指标：

- `eia.world_liquids_supply`
- `eia.world_liquids_demand`
- `eia.opec_liquids_supply`
- `eia.non_opec_liquids_supply`
- `eia.us_commercial_stocks_monthly`
- `derived.world_liquids_supply_demand_balance`

## 6. 数据质量接口

路径：

```text
data/quality/source_status.json
```

结构：

```json
{
  "as_of": "2026-06-26T04:27:22Z",
  "sources": [
    {
      "source_id": "eia.us_crude_commercial_stocks",
      "name": "US Commercial Crude Oil Stocks",
      "status": "ok",
      "requires_key": true,
      "access_cost": "free_key",
      "latest_observation": "2026-06-19",
      "records": 2282,
      "error": null,
      "source_url": "https://api.eia.gov/v2/seriesid/PET.WCESTUS1.W",
      "tested_at": "2026-06-26T04:26:22Z",
      "lag_days": 7
    }
  ]
}
```

字段说明：

| 字段 | 含义 |
|---|---|
| `source_id` | 本地数据源/series 标识 |
| `status` | `ok/missing_key/auth_error/degraded/empty/skipped_offline` |
| `latest_observation` | 最新观测期；周度 EIA 为统计周截至日，不是公布日 |
| `records` | 本地入仓观测数 |
| `lag_days` | 当前日期与最新观测期的天数差；STEO 月度未来预测可为 `null` |
| `tested_at` | 本次 ETL 测试时间，UTC |

## 7. 单位与前端展示规则

数据仓保留 EIA 原始单位，前端负责转换为中国投资者阅读习惯。

| 原始单位 | 数据仓含义 | 前端展示 | 转换 |
|---|---|---|---|
| `kbbl` | 千桶 | 万桶 | `value / 10` |
| `mbbl` | 百万桶 | 万桶 | `value * 100` |
| `kbd` | 千桶/日 | 万桶/日 | `value / 10` |
| `mbd` | 百万桶/日 | 万桶/日 | `value * 100` |
| `pct` | 百分比 | 百分比 | 不转换 |

例：

```text
412134 kbbl -> 41213.4 万桶
-6088 kbbl -> -608.8 万桶
13819 kbd -> 1381.9 万桶/日
```

## 8. EIA 发布日与观测日

EIA 周度库存一般在北京时间周三晚间公布：

- 美国夏令时：北京时间约 22:30
- 美国冬令时：北京时间约 23:30

但 EIA API 中的 `period/date/latest_observation` 是统计周截至日，通常为上周五，不是北京时间公布日。

例：

```text
北京时间 2026-06-24 晚公布
API latest_observation = 2026-06-19
```

因此页面顶部显示：

```text
最新EIA Weekly 期末2026-06-19（北京时间6月24日晚公布）
```

## 9. 前端读取约定

页面入口：

```text
web/inventory.html
```

读取顺序：

1. 读取 `data/normalized/snapshots/inventory.json`
2. 从 `cards` 渲染 5 个库存指标
3. 对每个 `card.series_id` 读取：

```text
data/normalized/series/{card.series_id}.json
```

4. 使用完整 `points` 绘制可滑动行情图：
   - 默认显示最近 156 周
   - 支持 1 年、3 年、5 年、全部
   - 支持滑块和拖动画布
   - 图中使用 `value` 画库存水平，使用 `change` 画周变动柱

## 10. 当前实测状态

最近一次实测：

```text
ETL 时间：2026-06-26T04:27:22Z
库存源状态：16/16 ok
最新 EIA 周度观测：2026-06-19
美国商业原油库存 records：2282
库欣库存 records：1159
汽油库存 records：1903
馏分油库存 records：2282
SPR records：2282
```

验证命令：

```powershell
C:\Users\LeVi\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m unittest discover -s tests
```

