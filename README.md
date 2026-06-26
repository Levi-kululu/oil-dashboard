# 原油数据看板

当前阶段聚焦“库存模块 v1”：先跑通 `EIA 数据抓取 -> 标准化数据仓 -> 派生库存指标 -> 数据质量状态 -> 最小库存页面`。

## 快速开始

```powershell
$env:EIA_API_KEY="your-eia-key"
C:\Users\LeVi\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m etl.inventory.run
```

默认会拉取 EIA 可返回的完整历史序列并覆盖本地数据仓。EIA 周度库存通常在北京时间周三晚间公布，公布后重新运行上述命令即可补充最新观测并刷新页面图表。

兼容入口也可用：

```powershell
C:\Users\LeVi\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m etl.run
```

无 key 或离线验证：

```powershell
C:\Users\LeVi\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m etl.inventory.run --offline
```

## 输出目录

- `data/raw/eia/*.json`：EIA 原始响应缓存。
- `data/normalized/series/*.json`：统一时间序列。
- `data/normalized/snapshots/inventory.json`：库存看板快照。
- `data/quality/source_status.json`：每个数据源状态、错误、最新观测日和滞后。

## 库存页面

先运行 ETL，再启动本地静态服务器：

```powershell
C:\Users\LeVi\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m http.server 8000
```

然后打开：

```text
http://localhost:8000/web/inventory.html
```

页面只读取本地 `data/` JSON，不直接访问外部 API。库存图表使用完整本地历史数据，可拖动画布或使用滑块切换历史区间。

## 当前口径

- 库存事实：EIA 周度商业原油、库欣、汽油、馏分油、SPR。
- 库存解释变量：美国原油产量、炼厂开工、原油净进口、汽油表需、馏分油表需。
- 全球背景：EIA STEO 月度全球供给、需求、OPEC/非 OPEC 供给、美国月度商业库存。
- 派生指标：周度变化、4 周均值变化、同比、5 年区间、5 年均值、季节性百分位、STEO 隐含库存变化。

行情、新闻、Polymarket 和 OOTT 暂不进入本阶段主流程。
