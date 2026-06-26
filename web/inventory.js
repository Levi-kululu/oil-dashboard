const root = "..";

const fmt = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
const chartState = new Map();
const PRIMARY_CARD_IDS = new Set([
  "eia.us_crude_commercial_stocks.metrics",
  "eia.cushing_stocks.metrics",
  "eia.us_gasoline_stocks.metrics",
  "eia.us_distillate_stocks.metrics",
]);

const DASHBOARD_GROUPS = [
  {
    title: "一、库存事实",
    subtitle: "先判断去库/累库方向，再看库欣、成品油和 SPR 是否验证主线。",
    ids: [
      "eia.us_crude_commercial_stocks.metrics",
      "eia.cushing_stocks.metrics",
      "eia.us_gasoline_stocks.metrics",
      "eia.us_distillate_stocks.metrics",
      "eia.us_spr.metrics",
    ],
  },
  {
    title: "二、供给与加工",
    subtitle: "炼厂开工率解释原油为什么被抽走，产量解释本土供给是否放大库存压力。",
    ids: ["eia.us_refinery_utilization", "eia.us_crude_production"],
  },
  {
    title: "三、贸易流",
    subtitle: "原油净进口上升会补充库存，净进口下降或出口走强会帮助去库。",
    ids: ["eia.us_crude_net_imports"],
  },
  {
    title: "四、需求近似",
    subtitle: "Product Supplied 是 WPSR 里的需求代理，用来验证汽油和柴油库存变化的质量。",
    ids: ["eia.us_gasoline_product_supplied", "eia.us_distillate_product_supplied"],
  },
];

const SERIES_LABELS = {
  "eia.us_crude_commercial_stocks": "美国商业原油库存（US Commercial Crude Oil Stocks）",
  "eia.us_crude_commercial_stocks.metrics": "美国商业原油库存（US Commercial Crude Oil Stocks）",
  "eia.cushing_stocks": "库欣原油库存（Cushing Crude Oil Stocks）",
  "eia.cushing_stocks.metrics": "库欣原油库存（Cushing Crude Oil Stocks）",
  "eia.us_gasoline_stocks": "美国汽油库存（US Total Motor Gasoline Stocks）",
  "eia.us_gasoline_stocks.metrics": "美国汽油库存（US Total Motor Gasoline Stocks）",
  "eia.us_distillate_stocks": "美国馏分油库存（US Distillate Fuel Oil Stocks）",
  "eia.us_distillate_stocks.metrics": "美国馏分油库存（US Distillate Fuel Oil Stocks）",
  "eia.us_spr": "美国战略石油储备（Strategic Petroleum Reserve）",
  "eia.us_spr.metrics": "美国战略石油储备（Strategic Petroleum Reserve）",
  "eia.us_crude_production": "美国原油产量（US Field Production of Crude Oil）",
  "eia.us_refinery_utilization": "美国炼厂开工率（US Refinery Utilization）",
  "eia.us_crude_net_imports": "美国原油净进口（US Crude Oil Net Imports）",
  "eia.us_gasoline_product_supplied": "美国汽油表观需求（Gasoline Product Supplied）",
  "eia.us_distillate_product_supplied": "美国馏分油表观需求（Distillate Product Supplied）",
  "eia.world_liquids_supply": "全球液体燃料供给（World Liquid Fuels Supply）",
  "eia.world_liquids_demand": "全球液体燃料需求（World Liquid Fuels Demand）",
  "eia.opec_liquids_supply": "欧佩克液体燃料供给（OPEC Liquid Fuels Supply）",
  "eia.non_opec_liquids_supply": "非欧佩克液体燃料供给（Non-OPEC Liquid Fuels Supply）",
  "eia.us_commercial_stocks_monthly": "美国商业库存月度预测（US Commercial Stocks Monthly）",
  "derived.world_liquids_supply_demand_balance": "全球隐含库存变化（World Supply-Demand Balance）",
};

const UNIT_LABELS = {
  kbbl: "万桶",
  mbbl: "万桶",
  kbd: "万桶/日",
  mbd: "万桶/日",
  pct: "百分比",
};

const FREQUENCY_LABELS = {
  weekly: "周度（weekly）",
  monthly: "月度（monthly）",
  daily: "日度（daily）",
  intraday: "日内（intraday）",
};

const DATA_NATURE_LABELS = {
  fact: "官方事实（fact）",
  derived: "派生指标（derived）",
  official_estimate: "官方估算（official estimate）",
  official_estimate_or_forecast: "官方估算/预测（official estimate/forecast）",
  forecast: "预测（forecast）",
  market_price: "市场价格（market price）",
  proxy: "代理指标（proxy）",
};

const SOURCE_TIER_LABELS = {
  official: "官方（official）",
  official_forecast: "官方预测（official forecast）",
  official_derived: "官方数据派生（official derived）",
  market_free: "免费市场源（market free）",
  official_proxy: "官方代理指标（official proxy）",
};

const STATUS_LABELS = {
  ok: "正常（ok）",
  degraded: "降级（degraded）",
  blocked: "阻断（blocked）",
  empty: "空数据（empty）",
  unknown: "未知（unknown）",
};

async function getJson(path) {
  try {
    const response = await fetch(`${root}/${path}`, { cache: "no-store" });
    if (response.ok) return response.json();
  } catch (error) {
    // Local file openings cannot fetch sibling JSON in most browsers.
  }
  const bundle = globalThis.INVENTORY_DATA_BUNDLE || {};
  if (bundle[path]) return JSON.parse(JSON.stringify(bundle[path]));
  throw new Error(`无法读取 ${path}。请运行 ETL 生成 web/inventory-data.js，或通过本地静态服务打开页面。`);
}

function label(map, value) {
  return map[value] || value || "暂无";
}

function missing() {
  return "暂无（n/a）";
}

function displayBeijingTimestamp(value) {
  if (!value) return missing();
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value.replace("T", " ");
  const beijing = new Date(date.getTime() + 8 * 60 * 60 * 1000);
  return beijing.toISOString().slice(0, 19).replace("T", " ");
}

function displayNumber(value, unit) {
  if (value == null) return missing();
  if (unit === "kbbl" || unit === "kbd") return fmt.format(value / 10);
  if (unit === "mbbl" || unit === "mbd") return fmt.format(value * 100);
  return fmt.format(value);
}

function displaySignedNumber(value, unit) {
  if (value == null) return missing();
  const number = displayNumber(Math.abs(value), unit);
  if (number === missing()) return number;
  return `${value > 0 ? "+" : value < 0 ? "-" : ""}${number}`;
}

function convertValue(value, unit) {
  if (!Number.isFinite(value)) return value;
  if (unit === "kbbl" || unit === "kbd") return value / 10;
  if (unit === "mbbl" || unit === "mbd") return value * 100;
  return value;
}

function eiaReleaseNote(weekEnding) {
  if (!weekEnding) return "";
  const date = new Date(`${weekEnding}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + 5);
  const month = date.getUTCMonth() + 1;
  const day = date.getUTCDate();
  return `（北京时间${month}月${day}日晚公布）`;
}

function eiaReleaseDate(weekEnding) {
  if (!weekEnding) return missing();
  const date = new Date(`${weekEnding}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + 5);
  return date.toISOString().slice(0, 10);
}

function seriesName(item) {
  return SERIES_LABELS[item.series_id] || `${item.name || "未命名指标"}（${item.series_id}）`;
}

function valueClass(value) {
  if (value == null) return "";
  return value > 0 ? "up" : value < 0 ? "down" : "";
}

function signalClassForChange(seriesId, change) {
  if (change == null || change === 0) return "neutral";
  if (seriesId.includes("_stocks") || seriesId.includes("cushing_stocks")) {
    return change < 0 ? "bullish" : "bearish";
  }
  if (seriesId.includes("refinery_utilization") || seriesId.includes("product_supplied")) {
    return change > 0 ? "bullish" : "bearish";
  }
  if (seriesId.includes("crude_production") || seriesId.includes("crude_net_imports")) {
    return change > 0 ? "bearish" : "bullish";
  }
  return "neutral";
}

function signalTextForChange(seriesId, change) {
  return {
    bullish: "偏利多",
    bearish: "偏利空",
    neutral: change == null ? "待接入" : "中性",
  }[signalClassForChange(seriesId, change)];
}

function seriesPath(seriesId) {
  return `data/normalized/series/${seriesId}.json`;
}

async function renderCards(snapshot) {
  const grid = document.getElementById("inventory-grid");
  const allItems = [...(snapshot.cards || []), ...(snapshot.context || []), ...(snapshot.steo || [])];
  const byId = new Map(allItems.map((item) => [item.series_id, item]));
  const groupItems = DASHBOARD_GROUPS.map((group) => ({
    ...group,
    items: group.ids.map((seriesId) => byId.get(seriesId)).filter(Boolean),
  })).filter((group) => group.items.length);

  if (!groupItems.length) {
    grid.innerHTML = `<div class="empty">暂无库存数据。请先运行库存 ETL，或检查 EIA_API_KEY。</div>`;
    return;
  }

  const loaded = new Map();
  await Promise.all(
    groupItems.flatMap((group) =>
      group.items.map(async (item) => {
        loaded.set(item.series_id, await loadSeries(seriesPath(item.series_id)));
      }),
    ),
  );

  grid.innerHTML = groupItems
    .map((group) => {
      const cards = group.items
        .map((item) => {
          const series = loaded.get(item.series_id);
          const card = enrichCardFromSeries(item, series);
          const m = card.metrics || {};
          const change = m.change == null ? missing() : displaySignedNumber(m.change, card.unit);
          const changePct = m.change_pct == null ? "" : `${m.change_pct > 0 ? "+" : ""}${fmt.format(m.change_pct)}%`;
          const signal = signalClassForChange(card.series_id, m.change);
          const signalText = signalTextForChange(card.series_id, m.change);
          return `
            <article class="inventory-card">
              <div class="inventory-head">
                <div class="quote-main">
                  <div class="card-topic ${signal}">${signalText}</div>
                  <h2>${seriesName(card)}</h2>
                  <div class="inventory-value">${displayNumber(m.value, card.unit)}</div>
                  <div class="inventory-change ${signal}">
                    <span>${change}</span>
                    <span>${changePct}</span>
                  </div>
                  <p>${card.latest_observation || missing()} · ${label(UNIT_LABELS, card.unit)}</p>
                </div>
                <div class="quote-stats" id="stats-${card.series_id.replaceAll(".", "-")}">
                  <h3>统计</h3>
                  <dl>
                    <div><dt>样本数</dt><dd>--</dd></div>
                    <div><dt>数据区间</dt><dd>--</dd></div>
                    <div><dt>平均值</dt><dd>--</dd></div>
                    <div><dt>中位数</dt><dd>--</dd></div>
                    <div><dt>标准差</dt><dd>--</dd></div>
                  </dl>
                </div>
              </div>
              <div class="chart-toolbar">
                <div class="date-band" id="range-label-${card.series_id.replaceAll(".", "-")}">加载历史区间</div>
                <div class="range-buttons" id="range-buttons-${card.series_id.replaceAll(".", "-")}">
                  <button type="button" data-weeks="52">1年</button>
                  <button type="button" data-weeks="156">3年</button>
                  <button type="button" data-weeks="260">5年</button>
                  <button type="button" data-weeks="all">全部</button>
                </div>
              </div>
              <div class="chart-stage">
                <canvas class="inventory-chart" id="chart-${card.series_id.replaceAll(".", "-")}" height="260"></canvas>
                <div class="chart-tooltip" id="tooltip-${card.series_id.replaceAll(".", "-")}" hidden></div>
              </div>
              <div class="chart-controls">
                <input id="range-${card.series_id.replaceAll(".", "-")}" type="range" min="0" value="0" />
              </div>
            </article>`;
        })
        .join("");
      return `
        <section class="dashboard-group">
          <div class="dashboard-group-head">
            <h2>${group.title}</h2>
            <p>${group.subtitle}</p>
          </div>
          <div class="dashboard-card-grid">${cards}</div>
        </section>`;
    })
    .join("");

  groupItems.forEach((group) => {
    group.items.forEach((item) => {
      setupInventoryChart(enrichCardFromSeries(item, loaded.get(item.series_id)), loaded.get(item.series_id), { weeks: 156 });
    });
  });
}

function enrichCardFromSeries(item, series) {
  const points = series?.points || [];
  const latest = points[points.length - 1] || {};
  const previous = points[points.length - 2] || {};
  const hasMetrics = item?.metrics && item.metrics.change !== undefined;
  if (hasMetrics) return item;
  const value = item?.metrics?.value ?? latest.value;
  const previousValue = previous.value;
  const change = Number.isFinite(value) && Number.isFinite(previousValue) ? value - previousValue : null;
  const changePct = Number.isFinite(change) && previousValue ? (change / previousValue) * 100 : null;
  return {
    ...item,
    latest_observation: item?.latest_observation || latest.date,
    metrics: {
      ...(item?.metrics || {}),
      value,
      change,
      change_pct: changePct,
    },
  };
}

function renderContext(snapshot) {
  const table = document.getElementById("context-table");
  const secondaryCards = (snapshot.cards || []).filter((item) => !PRIMARY_CARD_IDS.has(item.series_id));
  const rows = [...secondaryCards, ...(snapshot.context || []), ...(snapshot.steo || [])];
  table.innerHTML = rows
    .map((item) => {
      const m = item.metrics || {};
      return `
        <tr>
          <td>${seriesName(item)}</td>
          <td>${item.latest_observation || missing()}</td>
          <td>${displayNumber(m.value, item.unit)}</td>
          <td>${label(UNIT_LABELS, item.unit)}</td>
        </tr>`;
    })
    .join("");
}

function snapshotItem(snapshot, seriesId) {
  return [...(snapshot.cards || []), ...(snapshot.context || []), ...(snapshot.steo || [])].find((item) => item.series_id === seriesId);
}

function changePhrase(item) {
  const change = item?.metrics?.change;
  if (change == null) return "暂无周变化";
  if (change > 0) return `增加 ${displayNumber(change, item.unit)}`;
  if (change < 0) return `减少 ${displayNumber(Math.abs(change), item.unit)}`;
  return "基本持平";
}

function seasonalPhrase(item) {
  const metric = item?.metrics || {};
  if (metric.seasonal_deviation == null) return "";
  const direction = metric.seasonal_deviation >= 0 ? "高于" : "低于";
  const percentile = metric.seasonal_percentile == null ? "" : `，季节性分位 ${fmt.format(metric.seasonal_percentile)}%`;
  return `${direction}五年季节均值 ${displayNumber(Math.abs(metric.seasonal_deviation), item.unit)}${percentile}`;
}

function yoyPhrase(item) {
  const change = item?.metrics?.yoy_change;
  const pct = item?.metrics?.yoy_change_pct;
  if (change == null && pct == null) return "同比待接入";
  const changeText = change == null ? "" : displaySignedNumber(change, item.unit);
  const pctText = pct == null ? "" : `${pct > 0 ? "+" : ""}${fmt.format(pct)}%`;
  return [changeText, pctText].filter(Boolean).join(" / ");
}

function reportValue(item) {
  if (!item?.metrics) return missing();
  return `${displayNumber(item.metrics.value, item.unit)} ${label(UNIT_LABELS, item.unit)}`;
}

function reportChange(item) {
  if (!item?.metrics || item.metrics.change == null) return "待接入";
  return `${displaySignedNumber(item.metrics.change, item.unit)} ${label(UNIT_LABELS, item.unit)}`;
}

function directionWord(change, drawWord = "去库", buildWord = "补库") {
  if (change == null) return "变化待确认";
  if (change < 0) return drawWord;
  if (change > 0) return buildWord;
  return "基本持平";
}

function officialStockLine(name, item) {
  if (!item?.metrics) return `${name}数据待接入。`;
  const verb = item.metrics.change < 0 ? "decreased" : item.metrics.change > 0 ? "increased" : "were unchanged";
  const change = item.metrics.change == null ? "an unknown amount" : `${formatWpsrValue(Math.abs(item.metrics.change), item.unit)} ${wpsrUnit(item.unit)}`;
  const level = `${formatWpsrValue(item.metrics.value, item.unit)} ${wpsrUnit(item.unit)}`;
  return `${name} inventories ${verb} by ${change} from the previous week. At ${level}, ${name} inventories are ${wpsrSeasonalPosition(item)}.`;
}

function officialFlowLine(name, item) {
  if (!item?.metrics) return `${name}数据待接入。`;
  return `${name} averaged ${formatWpsrValue(item.metrics.value, item.unit)} ${wpsrUnit(item.unit)} during the week.`;
}

function stockMeaning(item, productName, bullishLabel, bearishLabel) {
  const change = item?.metrics?.change;
  const seasonal = seasonalPhrase(item);
  if (change == null) return `${productName}变化还没有接入，暂时不能形成方向判断。`;
  if (change < 0) return `${productName}去库，说明当周供需偏紧，${bullishLabel}${seasonal ? `；同时${seasonal}，库存安全垫偏薄` : ""}。`;
  if (change > 0) return `${productName}累库，说明当周供应或产出超过终端吸收，${bearishLabel}${seasonal ? `；不过${seasonal}，需要结合库存绝对位置判断压力大小` : ""}。`;
  return `${productName}库存基本持平，单周方向信号不强，需要看需求和贸易流确认。`;
}

function formatWpsrValue(value, unit) {
  if (value == null) return "n/a";
  if (unit === "pct") return fmt.format(value);
  if (unit === "kbbl" || unit === "kbd") return fmt.format(value / 1000);
  return fmt.format(value);
}

function wpsrUnit(unit) {
  if (unit === "kbbl" || unit === "mbbl") return "million barrels";
  if (unit === "kbd" || unit === "mbd") return "million barrels per day";
  if (unit === "pct") return "percent";
  return unit || "";
}

function wpsrSeasonalPosition(item) {
  const deviation = item?.metrics?.seasonal_deviation;
  if (deviation == null) return "pending comparison with the five-year average";
  const pct = item.metrics.seasonal_5y_avg ? Math.abs((deviation / item.metrics.seasonal_5y_avg) * 100) : null;
  const pctText = pct == null ? "" : `about ${fmt.format(pct)}% `;
  return `${pctText}${deviation < 0 ? "below" : "above"} the five-year average for this time of year`;
}

function quotePair(source, read) {
  return `“${source}”——${read}`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function signalLabel(signal) {
  return {
    bullish: "偏利多",
    bearish: "偏利空",
    mixed: "多空混合",
    neutral: "中性",
  }[signal] || "待判断";
}

function reportSignalClass(value, bullishWhenNegative = true) {
  if (value == null || value === 0) return "neutral";
  const bullish = bullishWhenNegative ? value < 0 : value > 0;
  return bullish ? "bullish" : "bearish";
}

function renderWpsrReport(snapshot) {
  const panel = document.getElementById("wpsr-panel");
  if (!panel) return;

  const crude = snapshotItem(snapshot, "eia.us_crude_commercial_stocks.metrics");
  const cushing = snapshotItem(snapshot, "eia.cushing_stocks.metrics");
  const gasoline = snapshotItem(snapshot, "eia.us_gasoline_stocks.metrics");
  const distillate = snapshotItem(snapshot, "eia.us_distillate_stocks.metrics");
  const spr = snapshotItem(snapshot, "eia.us_spr.metrics");
  const refinery = snapshotItem(snapshot, "eia.us_refinery_utilization");
  const production = snapshotItem(snapshot, "eia.us_crude_production");
  const netImports = snapshotItem(snapshot, "eia.us_crude_net_imports");
  const gasolineDemand = snapshotItem(snapshot, "eia.us_gasoline_product_supplied");
  const distillateDemand = snapshotItem(snapshot, "eia.us_distillate_product_supplied");

  const subtitle = document.getElementById("wpsr-subtitle");
  subtitle.textContent = `数据周截至 ${snapshot.latest_eia_week || missing()}，常规 WPSR 发布日 ${eiaReleaseDate(snapshot.latest_eia_week)}。`;

  const crudeChange = crude?.metrics?.change;
  const gasolineChange = gasoline?.metrics?.change;
  const distillateChange = distillate?.metrics?.change;
  const score = [
    crudeChange != null ? (crudeChange < 0 ? 2 : -2) : 0,
    cushing?.metrics?.change != null ? (cushing.metrics.change < 0 ? 1 : -1) : 0,
    gasolineChange != null ? (gasolineChange < 0 ? 1 : -1) : 0,
    distillateChange != null ? (distillateChange < 0 ? 1 : -1) : 0,
    refinery?.metrics?.value >= 94 ? 0.5 : 0,
  ].reduce((sum, item) => sum + item, 0);
  const tilt = score >= 2 ? "原油端偏利多" : score <= -2 ? "库存端偏利空" : "多空交织";
  const productTilt = gasolineChange > 0 && distillateChange > 0 ? "成品油偏中性偏空" : gasolineChange < 0 && distillateChange < 0 ? "成品油偏利多" : "成品油分化";
  const oneLine = `这周报告对原油${tilt.replace("原油端", "")}、对${productTilt}：商业原油${directionWord(crudeChange)}，炼厂开工维持在 ${displayNumber(refinery?.metrics?.value, refinery?.unit)}%；汽油${directionWord(gasolineChange)}，馏分油${directionWord(distillateChange)}。`;
  const summary = document.getElementById("wpsr-summary");
  summary.innerHTML = `
    <div>
      <span class="report-kicker">一句话结论</span>
      <strong>${tilt}，${productTilt}</strong>
      <p>${oneLine}</p>
    </div>
    <div class="report-source">
      <a href="https://www.eia.gov/petroleum/supply/weekly/pdf/wpsrall.pdf" target="_blank" rel="noreferrer">打开最新 PDF</a>
      <a href="https://www.eia.gov/petroleum/supply/weekly/" target="_blank" rel="noreferrer">查看 CSV/XLS</a>
    </div>
  `;

  const coreRows = [
    ["商业原油库存，不含 SPR", reportValue(crude), reportChange(crude), seasonalPhrase(crude) || yoyPhrase(crude)],
    ["库欣原油库存", reportValue(cushing), reportChange(cushing), seasonalPhrase(cushing) || yoyPhrase(cushing)],
    ["SPR 战略储备", reportValue(spr), reportChange(spr), yoyPhrase(spr)],
    ["汽油库存", reportValue(gasoline), reportChange(gasoline), seasonalPhrase(gasoline) || yoyPhrase(gasoline)],
    ["馏分油库存", reportValue(distillate), reportChange(distillate), seasonalPhrase(distillate) || yoyPhrase(distillate)],
    ["丙烷/丙烯库存", "待接入 WPSR 字段", "待接入", "对应 WPSR Table 1 / Table 6"],
    ["炼厂开工率", reportValue(refinery), "周变化待接入", "对应 WPSR Table 2"],
    ["美国原油产量", reportValue(production), "周变化待接入", "对应 WPSR Table 1 / Table 9"],
    ["原油净进口", reportValue(netImports), "周变化待接入", "原油进口/出口拆分待接入"],
  ];
  const wpsr = snapshot.wpsr || {};
  const keySentences = Array.isArray(wpsr.key_sentences) ? wpsr.key_sentences : [];
  const sourceLabel = wpsr.source_pdf ? wpsr.source_pdf.split(/[\\/]/).pop() : "本句待 PDF 原文接入";
  const sentenceRows = keySentences.length
    ? keySentences
        .map(
          (item) => `
            <div class="analysis-pair ${escapeHtml(item.signal || "neutral")}">
              <div class="sentence-meta">
                <span>${escapeHtml(signalLabel(item.signal))}</span>
                <span>${escapeHtml(item.table_ref || "WPSR")}</span>
              </div>
              <p>${escapeHtml(quotePair(item.source_text, item.interpretation))}</p>
            </div>`,
        )
        .join("")
    : `
      <div class="analysis-pair neutral">
        <div class="sentence-meta">
          <span>待接入</span>
          <span>WPSR PDF</span>
        </div>
        <p>“本句待 PDF 原文接入。”——当前快照没有解析到 WPSR 官方原句，不能用数据生成句冒充原文。</p>
      </div>`;
  document.getElementById("wpsr-grid").innerHTML = `
    <section class="report-section report-section-wide">
      <h3>WPSR 原文重要句子</h3>
      <p class="report-note">来源：${escapeHtml(sourceLabel)}；只展示 PDF 官方原文或表格原文摘录，缺失时不仿写。</p>
      <div class="analysis-pairs">
        ${sentenceRows}
      </div>
    </section>

    <section class="report-section report-section-wide">
      <h3>核心数据</h3>
      <table class="report-table">
        <thead>
          <tr>
            <th>项目</th>
            <th>最新</th>
            <th>周变化</th>
            <th>同比/背景</th>
          </tr>
        </thead>
        <tbody>
          ${coreRows
            .map(
              ([name, value, change, background]) => `
                <tr>
                  <td>${name}</td>
                  <td>${value}</td>
                  <td>${change}</td>
                  <td>${background}</td>
                </tr>`,
            )
            .join("")}
        </tbody>
      </table>
    </section>

    <section class="report-section">
      <h3>需求端</h3>
      <p>当前看板使用 EIA Product Supplied 作为需求近似指标。汽油表观需求为 <strong>${reportValue(gasolineDemand)}</strong>，馏分油表观需求为 <strong>${reportValue(distillateDemand)}</strong>。四周均值、航煤和总产品供应量还需要继续接入 WPSR 对应字段，接入后这里会按“总需求 - 汽油 - 馏分油 - 航煤”的结构自动展开。</p>
    </section>

    <section class="report-section">
      <h3>价格</h3>
      <p>零售汽油、柴油和现货价格尚未进入当前 ETL。模板保留这一段，后续接入 WPSR Table 11、Table 12、Table 14 后，会自动显示周环比、同比和 WTI/成品油同步变化。</p>
    </section>

    <section class="report-section report-section-wide">
      <h3>解读</h3>
      <p>本周最强信号是商业原油${changePhrase(crude)}，库欣${changePhrase(cushing)}，且炼厂开工率处在 <strong>${displayNumber(refinery?.metrics?.value, refinery?.unit)}%</strong>。这说明原油端库存压力偏低，对油价本身更偏支撑。</p>
      <p>但成品油端需要拆开看：汽油库存${changePhrase(gasoline)}，馏分油库存${changePhrase(distillate)}。如果成品油补库同时需求指标走弱，说明终端消费没有完全跟上炼厂高负荷，原油端和成品油端会出现分化。</p>
      <p>贸易流方面，当前已接入原油净进口 <strong>${reportValue(netImports)}</strong>。原油进口、原油出口、产品净出口拆分接入后，可进一步判断库存变化来自美国内需、炼厂加工，还是进出口流向。</p>
    </section>
  `;

  const mappings = [
    ["库存事实", "商业原油、库欣、汽油、馏分油、SPR", "先判断去库/累库方向和五年季节性位置"],
    ["供给与加工", "美国原油产量、炼厂开工率", "解释原油被抽走还是供应增加"],
    ["贸易流", "原油净进口、产品进出口", "区分库存变化来自内需还是进出口"],
    ["需求近似", "汽油/馏分油 Product Supplied", "验证成品油库存变化是否有需求配合"],
  ];
  document.getElementById("wpsr-map").innerHTML = mappings
    .map(
      ([topic, fields, use]) => `
        <div>
          <span>${topic}</span>
          <strong>${fields}</strong>
          <p>${use}</p>
        </div>`,
    )
    .join("");
}

function scale(points, width, height, padding, key = "value") {
  const values = points.map((p) => p[key]).filter((v) => Number.isFinite(v));
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  return {
    x: (index) => padding + (index / Math.max(points.length - 1, 1)) * (width - padding * 2),
    y: (value) => height - padding - ((value - min) / span) * (height - padding * 2),
  };
}

function drawAxisLabel(ctx, text, x, y) {
  ctx.fillStyle = "#66737c";
  ctx.font = "12px Segoe UI";
  ctx.fillText(text, x, y);
}

function drawLine(ctx, points, x, y, color, key = "value", width = 2) {
  ctx.beginPath();
  points.forEach((point, index) => {
    const value = point[key];
    if (!Number.isFinite(value)) return;
    const px = x(index);
    const py = y(value);
    if (index === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  });
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.stroke();
}

function drawBars(ctx, points, x, zeroY, y, seriesId, key = "change") {
  const barWidth = Math.max(2, Math.min(8, Math.floor((x(1) - x(0)) * 0.65)));
  points.forEach((point, index) => {
    const value = point[key];
    if (!Number.isFinite(value)) return;
    const px = x(index) - barWidth / 2;
    const py = y(value);
    const signal = signalClassForChange(seriesId, value);
    ctx.fillStyle = signal === "bullish" ? "rgba(55, 137, 91, 0.58)" : signal === "bearish" ? "rgba(196, 71, 61, 0.58)" : "rgba(104, 115, 128, 0.45)";
    ctx.fillRect(px, Math.min(py, zeroY), barWidth, Math.max(1, Math.abs(zeroY - py)));
  });
}

function normalizeChartPoints(series) {
  return (series.points || []).map((point) => ({
    ...point,
    value: convertValue(point.value, series.unit),
    change: convertValue(point.change, series.unit),
  })).map((point, index, points) => ({
    ...point,
    change: Number.isFinite(point.change) ? point.change : index > 0 && Number.isFinite(point.value) && Number.isFinite(points[index - 1].value) ? point.value - points[index - 1].value : point.change,
  }));
}

function visibleWindow(points, start, size) {
  return points.slice(start, Math.min(start + size, points.length));
}

function setupInventoryChart(card, series, options = {}) {
  const chartId = card.series_id.replaceAll(".", "-");
  const canvas = document.getElementById(`chart-${chartId}`);
  const slider = document.getElementById(`range-${chartId}`);
  const labelEl = document.getElementById(`range-label-${chartId}`);
  const statsEl = document.getElementById(`stats-${chartId}`);
  const tooltip = document.getElementById(`tooltip-${chartId}`);
  const rangeButtons = document.getElementById(`range-buttons-${chartId}`);
  const allPoints = normalizeChartPoints(series);
  const windowSize = Math.min(options.weeks || 156, allPoints.length);
  const state = {
    allPoints,
    canvas,
    labelEl,
    series,
    slider,
    statsEl,
    tooltip,
    start: Math.max(0, allPoints.length - windowSize),
    windowSize,
    dragStartX: null,
    dragStartIndex: null,
    hoverIndex: null,
  };
  chartState.set(chartId, state);
  slider.max = String(Math.max(0, allPoints.length - state.windowSize));
  slider.value = String(state.start);
  slider.disabled = Number(slider.max) === 0;
  slider.addEventListener("input", () => {
    state.start = Number(slider.value);
    drawInventoryChart(state);
  });
  rangeButtons.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-weeks]");
    if (!button) return;
    const value = button.dataset.weeks;
    const nextSize = value === "all" ? allPoints.length : Number(value);
    state.windowSize = Math.min(nextSize, allPoints.length);
    const nextMax = Math.max(0, allPoints.length - state.windowSize);
    state.start = nextMax;
    slider.max = String(nextMax);
    slider.value = String(nextMax);
    slider.disabled = nextMax === 0;
    rangeButtons.querySelectorAll("button").forEach((item) => item.classList.toggle("active", item === button));
    drawInventoryChart(state);
  });
  rangeButtons.querySelector('button[data-weeks="156"]')?.classList.add("active");
  canvas.addEventListener("pointerdown", (event) => {
    state.dragStartX = event.clientX;
    state.dragStartIndex = state.start;
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener("pointermove", (event) => {
    const rect = canvas.getBoundingClientRect();
    const points = visibleWindow(state.allPoints, state.start, state.windowSize);
    state.hoverIndex = Math.max(0, Math.min(points.length - 1, Math.round(((event.clientX - rect.left - 42) / Math.max(rect.width - 94, 1)) * (points.length - 1))));
    if (state.dragStartX == null || state.dragStartIndex == null) {
      drawInventoryChart(state);
      return;
    }
    const width = rect.width || 1;
    const maxStart = Math.max(0, allPoints.length - state.windowSize);
    const pointsMoved = Math.round(((state.dragStartX - event.clientX) / width) * state.windowSize);
    state.start = Math.max(0, Math.min(maxStart, state.dragStartIndex + pointsMoved));
    slider.value = String(state.start);
    drawInventoryChart(state);
    return;
  });
  canvas.addEventListener("pointerenter", () => {
    canvas.classList.add("hovering");
  });
  canvas.addEventListener("pointerleave", () => {
    state.hoverIndex = null;
    tooltip.hidden = true;
    canvas.classList.remove("hovering");
    drawInventoryChart(state);
  });
  canvas.addEventListener("pointerup", () => {
    state.dragStartX = null;
    state.dragStartIndex = null;
  });
  canvas.addEventListener("pointercancel", () => {
    state.dragStartX = null;
    state.dragStartIndex = null;
  });
  drawInventoryChart(state);
}

function drawInventoryChart(state) {
  const { allPoints, canvas, labelEl, series, start, statsEl, tooltip, windowSize } = state;
  const ctx = canvas.getContext("2d");
  const rect = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.max(320, Math.floor(rect.width * dpr));
  canvas.height = Math.floor((rect.height || Number(canvas.getAttribute("height")) || 260) * dpr);
  ctx.scale(dpr, dpr);
  const width = canvas.width / dpr;
  const height = canvas.height / dpr;
  ctx.clearRect(0, 0, width, height);

  const points = visibleWindow(allPoints, start, windowSize);
  if (!points.length) {
    ctx.fillStyle = "#66737c";
    ctx.font = "13px Segoe UI";
    ctx.fillText("暂无可绘制数据", 16, 32);
    labelEl.textContent = "暂无历史数据";
    return;
  }
  labelEl.textContent = `${points[0].date} 至 ${points[points.length - 1].date} · 共${allPoints.length}个观测`;
  renderStats(statsEl, points, series.unit);

  const plot = {
    left: 42,
    right: width - 52,
    top: 24,
    mid: Math.floor(height * 0.67),
    barTop: Math.floor(height * 0.75),
    bottom: height - 30,
  };
  const plotWidth = Math.max(1, plot.right - plot.left);
  const plotHeight = Math.max(1, plot.mid - plot.top);
  const barHeight = Math.max(1, plot.bottom - plot.barTop);
  const valueValues = points.map((p) => p.value).filter((v) => Number.isFinite(v));
  const valueMin = Math.min(...valueValues);
  const valueMax = Math.max(...valueValues);
  const valuePad = (valueMax - valueMin || 1) * 0.08;
  const minY = valueMin - valuePad;
  const maxY = valueMax + valuePad;
  const x = (index) => plot.left + (index / Math.max(points.length - 1, 1)) * plotWidth;
  const y = (value) => plot.mid - ((value - minY) / (maxY - minY || 1)) * plotHeight;
  const changeValues = points.map((p) => p.change).filter((v) => Number.isFinite(v));
  const maxAbsChange = Math.max(...changeValues.map((v) => Math.abs(v)), 1);
  const barY = (value) => plot.barTop + (maxAbsChange - value) / (maxAbsChange * 2) * barHeight;
  const zeroY = barY(0);

  const background = ctx.createLinearGradient(0, 0, 0, height);
  background.addColorStop(0, "#ffffff");
  background.addColorStop(1, "#f8fbff");
  ctx.fillStyle = background;
  ctx.fillRect(0, 0, width, height);
  ctx.strokeStyle = "#edf1f3";
  ctx.lineWidth = 1;
  for (let i = 0; i < 5; i += 1) {
    const gy = plot.top + (i / 4) * plotHeight;
    const value = maxY - (i / 4) * (maxY - minY);
    ctx.beginPath();
    ctx.moveTo(plot.left, gy);
    ctx.lineTo(plot.right, gy);
    ctx.stroke();
    drawRightAxisLabel(ctx, fmt.format(value), plot.right + 8, gy + 4);
  }

  for (let i = 0; i < 4; i += 1) {
    const index = Math.round((i / 3) * (points.length - 1));
    const gx = x(index);
    ctx.strokeStyle = "#f3f6f7";
    ctx.beginPath();
    ctx.moveTo(gx, plot.top);
    ctx.lineTo(gx, plot.bottom);
    ctx.stroke();
    drawAxisLabel(ctx, points[index].date, Math.min(gx, width - 96), height - 8);
  }

  drawArea(ctx, points, x, y, plot, "#3159b7");
  drawLine(ctx, points, x, y, "#3159b7", "value", 2.25);
  const lastPoint = points[points.length - 1];
  const lastX = x(points.length - 1);
  const lastY = y(lastPoint.value);
  drawLastValueMarker(ctx, lastX, lastY, fmt.format(lastPoint.value), width, "#1f5aa6");

  ctx.strokeStyle = "#d8e0e4";
  ctx.beginPath();
  ctx.moveTo(plot.left, zeroY);
  ctx.lineTo(plot.right, zeroY);
  ctx.stroke();
  drawBars(ctx, points, x, zeroY, barY, series.series_id);

  drawAxisLabel(ctx, `库存水平（${label(UNIT_LABELS, series.unit)}）`, plot.left, 14);
  drawAxisLabel(ctx, `周变动（${label(UNIT_LABELS, series.unit)}）`, plot.left, plot.barTop - 10);

  if (state.hoverIndex != null && points[state.hoverIndex]) {
    drawCrosshair(ctx, state, points, x, y, plot);
  } else {
    tooltip.hidden = true;
  }
}

function renderStats(target, points, unit) {
  if (!target || !points.length) return;
  const values = points.map((point) => point.value).filter(Number.isFinite);
  const sorted = [...values].sort((a, b) => a - b);
  const average = values.reduce((sum, value) => sum + value, 0) / values.length;
  const median = sorted.length % 2 ? sorted[(sorted.length - 1) / 2] : (sorted[sorted.length / 2 - 1] + sorted[sorted.length / 2]) / 2;
  const variance = values.reduce((sum, value) => sum + (value - average) ** 2, 0) / values.length;
  const std = Math.sqrt(variance);
  const unitLabel = label(UNIT_LABELS, unit);
  target.querySelector("dl").innerHTML = `
    <div><dt>样本数</dt><dd>${values.length}</dd></div>
    <div><dt>数据区间</dt><dd>${fmt.format(Math.min(...values))}-${fmt.format(Math.max(...values))}</dd></div>
    <div><dt>平均值</dt><dd>${fmt.format(average)} ${unitLabel}</dd></div>
    <div><dt>中位数</dt><dd>${fmt.format(median)} ${unitLabel}</dd></div>
    <div><dt>标准差</dt><dd>${fmt.format(std)}</dd></div>
  `;
}

function drawArea(ctx, points, x, y, plot, color) {
  if (!points.length) return;
  const area = ctx.createLinearGradient(0, plot.top, 0, plot.mid);
  area.addColorStop(0, "rgba(49, 89, 183, 0.2)");
  area.addColorStop(1, "rgba(49, 89, 183, 0)");
  ctx.beginPath();
  points.forEach((point, index) => {
    const px = x(index);
    const py = y(point.value);
    if (index === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  });
  ctx.lineTo(x(points.length - 1), plot.mid);
  ctx.lineTo(x(0), plot.mid);
  ctx.closePath();
  ctx.fillStyle = area;
  ctx.fill();
  ctx.shadowBlur = 10;
  ctx.shadowColor = "rgba(49, 89, 183, 0.18)";
  ctx.strokeStyle = color;
  ctx.shadowBlur = 0;
}

function drawRightAxisLabel(ctx, text, x, y) {
  ctx.fillStyle = "#66737c";
  ctx.font = "11px Segoe UI";
  ctx.fillText(text, x, y);
}

function drawLastValueMarker(ctx, x, y, text, width, color) {
  const markerWidth = Math.max(54, text.length * 7 + 14);
  const markerX = Math.min(width - markerWidth - 2, x + 6);
  ctx.fillStyle = color;
  ctx.fillRect(markerX, y - 11, markerWidth, 22);
  ctx.fillStyle = "#ffffff";
  ctx.font = "12px Segoe UI";
  ctx.fillText(text, markerX + 7, y + 4);
  ctx.beginPath();
  ctx.arc(x, y, 3.2, 0, Math.PI * 2);
  ctx.fillStyle = color;
  ctx.fill();
}

function drawCrosshair(ctx, state, points, x, y, plot) {
  const point = points[state.hoverIndex];
  const px = x(state.hoverIndex);
  const py = y(point.value);
  ctx.save();
  ctx.setLineDash([4, 4]);
  ctx.strokeStyle = "rgba(23, 32, 38, 0.45)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(px, plot.top);
  ctx.lineTo(px, plot.bottom);
  ctx.moveTo(plot.left, py);
  ctx.lineTo(plot.right, py);
  ctx.stroke();
  ctx.restore();
  const rect = state.canvas.getBoundingClientRect();
  state.tooltip.hidden = false;
  state.tooltip.innerHTML = `${point.date}<br>库存 ${fmt.format(point.value)} ${label(UNIT_LABELS, state.series.unit)}<br>周变动 ${Number.isFinite(point.change) ? fmt.format(point.change) : "暂无"} ${label(UNIT_LABELS, state.series.unit)}`;
  state.tooltip.style.left = `${state.canvas.offsetLeft + Math.min(rect.width - 150, Math.max(8, px + 8))}px`;
  state.tooltip.style.top = `${state.canvas.offsetTop + Math.max(8, py - 64)}px`;
}

async function loadSeries(path) {
  return getJson(path);
}

async function main() {
  const snapshot = await getJson("data/normalized/snapshots/inventory.json");
  const quality = snapshot.status || {};
  const pill = document.getElementById("quality-pill");
  pill.textContent = label(STATUS_LABELS, quality.overall || "unknown");
  pill.className = `quality ${quality.overall || ""}`;
  document.getElementById("status-line").textContent = `北京时间${displayBeijingTimestamp(snapshot.as_of)} · 最新EIA Weekly 期末${snapshot.latest_eia_week || missing()} ${eiaReleaseNote(snapshot.latest_eia_week)}`;
  await renderCards(snapshot);
  renderWpsrReport(snapshot);
  renderContext(snapshot);
}

main().catch((error) => {
  document.getElementById("quality-pill").textContent = "降级（degraded）";
  document.getElementById("quality-pill").className = "quality degraded";
  document.getElementById("status-line").textContent = error.message;
  document.getElementById("inventory-grid").innerHTML = `<div class="empty">无法读取本地库存数据。请先运行 ETL，并通过本地静态服务器打开 web/inventory.html。</div>`;
});
