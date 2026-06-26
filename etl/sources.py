from __future__ import annotations

import json
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import quote, urlencode
from xml.etree import ElementTree

from .catalog import (
    EIA_INTL_COUNTRIES,
    EIA_SERIES,
    FRED_SERIES,
    NEWS_QUERIES,
    STEO_SERIES,
    YAHOO_MARKET_SYMBOLS,
)
from .http import add_query, fetch_text
from .schema import make_series, make_status, utc_now


def _eia_points(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = payload.get("response", {}).get("data", [])
    points: list[dict[str, Any]] = []
    for row in rows:
        value = row.get("value")
        period = row.get("period")
        if period is None or value in (None, ""):
            continue
        try:
            points.append({"date": str(period), "value": float(value)})
        except (TypeError, ValueError):
            continue
    return sorted(points, key=lambda item: item["date"])


def fetch_eia_series(settings, *, offline: bool = False) -> tuple[list[dict], list[dict]]:
    statuses: list[dict] = []
    series: list[dict] = []
    if not settings.eia_api_key:
        statuses.append(make_status("eia", "EIA Open Data", "requires_key", requires_key=True, access_cost="free_key"))
        return series, statuses
    if offline:
        statuses.append(make_status("eia", "EIA Open Data", "skipped_offline", requires_key=True, access_cost="free_key"))
        return series, statuses

    specs = []
    for key, meta in EIA_SERIES.items():
        specs.append((key, meta["external_id"], meta))
    for key, (external_id, name, category) in STEO_SERIES.items():
        specs.append(
            (
                key,
                external_id,
                {
                    "name": name,
                    "category": category,
                    "frequency": "monthly",
                    "unit": "mbd" if category in {"supply", "demand"} else "mbbl" if category == "inventory" else "count",
                    "data_nature": "forecast",
                    "is_forecast": True,
                    "is_proxy": False,
                },
            )
        )
    for key, (country_code, name) in EIA_INTL_COUNTRIES.items():
        specs.append(
            (
                key,
                f"INTL.57-1-{country_code}-TBPD.M",
                {
                    "name": name,
                    "category": "supply",
                    "frequency": "monthly",
                    "unit": "kbd",
                    "data_nature": "fact",
                    "is_forecast": False,
                    "is_proxy": False,
                },
            )
        )

    for key, external_id, meta in specs:
        url = add_query(
            f"https://api.eia.gov/v2/seriesid/{external_id}",
            {"api_key": settings.eia_api_key, "start": settings.data_start_date},
        )
        result = fetch_text(url, timeout=settings.timeout_seconds)
        if not result.ok:
            statuses.append(
                make_status(
                    f"eia.{key}",
                    meta["name"],
                    "error",
                    requires_key=True,
                    access_cost="free_key",
                    error=result.error or result.text[:300],
                    source_url=result.url,
                )
            )
            continue
        points = _eia_points(result.json())
        envelope = make_series(
            series_id=f"eia.{key}",
            name=meta["name"],
            category=meta["category"],
            frequency=meta["frequency"],
            unit=meta["unit"],
            source="EIA",
            source_url=f"https://api.eia.gov/v2/seriesid/{external_id}",
            source_tier="official",
            data_nature=meta["data_nature"],
            points=points,
            requires_key=True,
            access_cost="free_key",
            is_estimate=meta["data_nature"] == "official_estimate",
            is_forecast=bool(meta["is_forecast"]),
            is_proxy=bool(meta["is_proxy"]),
        )
        series.append(envelope)
        statuses.append(
            make_status(
                f"eia.{key}",
                meta["name"],
                "ok" if points else "empty",
                requires_key=True,
                access_cost="free_key",
                latest_observation=envelope["latest_observation"],
                records=len(points),
                source_url=envelope["source_url"],
            )
        )
    return series, statuses


def fetch_fred_series(settings, *, offline: bool = False) -> tuple[list[dict], list[dict]]:
    statuses: list[dict] = []
    series: list[dict] = []
    if not settings.fred_api_key:
        statuses.append(make_status("fred", "FRED", "requires_key", requires_key=True, access_cost="free_key"))
        return series, statuses
    if offline:
        statuses.append(make_status("fred", "FRED", "skipped_offline", requires_key=True, access_cost="free_key"))
        return series, statuses

    for key, (external_id, name, category, unit) in FRED_SERIES.items():
        url = add_query(
            "https://api.stlouisfed.org/fred/series/observations",
            {
                "series_id": external_id,
                "api_key": settings.fred_api_key,
                "file_type": "json",
                "observation_start": settings.data_start_date,
            },
        )
        result = fetch_text(url, timeout=settings.timeout_seconds)
        if not result.ok:
            statuses.append(
                make_status(
                    f"fred.{key}",
                    name,
                    "error",
                    requires_key=True,
                    access_cost="free_key",
                    error=result.error or result.text[:300],
                    source_url=result.url,
                )
            )
            continue
        points = []
        for row in result.json().get("observations", []):
            if row.get("value") in (None, "."):
                continue
            try:
                points.append({"date": row["date"], "value": float(row["value"])})
            except (KeyError, TypeError, ValueError):
                continue
        envelope = make_series(
            series_id=f"fred.{key}",
            name=name,
            category=category,
            frequency="daily",
            unit=unit,
            source="FRED",
            source_url=f"https://fred.stlouisfed.org/series/{external_id}",
            source_tier="official",
            data_nature="market_price" if category == "price" else "fact",
            points=points,
            requires_key=True,
            access_cost="free_key",
        )
        series.append(envelope)
        statuses.append(
            make_status(
                f"fred.{key}",
                name,
                "ok" if points else "empty",
                requires_key=True,
                access_cost="free_key",
                latest_observation=envelope["latest_observation"],
                records=len(points),
                source_url=envelope["source_url"],
            )
        )
    return series, statuses


def fetch_cftc(settings, *, offline: bool = False) -> tuple[list[dict], list[dict]]:
    name = "CFTC WTI Managed Money Positioning"
    url = "https://publicreporting.cftc.gov/resource/72hh-3qpy.json"
    if offline:
        return [], [make_status("cftc.wti", name, "skipped_offline", source_url=url)]
    target = add_query(url, {"$limit": 250, "cftc_contract_market_code": "067651"})
    result = fetch_text(target, timeout=settings.timeout_seconds)
    if not result.ok:
        return [], [make_status("cftc.wti", name, "error", error=result.error or result.text[:300], source_url=target)]
    rows = json.loads(result.text)
    points = []
    for row in rows:
        date = (row.get("report_date_as_yyyy_mm_dd") or "")[:10]
        try:
            long_all = float(row.get("m_money_positions_long_all") or 0)
            short_all = float(row.get("m_money_positions_short_all") or 0)
        except ValueError:
            continue
        if date:
            points.append({"date": date, "value": long_all - short_all})
    points.sort(key=lambda item: item["date"])
    envelope = make_series(
        series_id="cftc.wti_managed_money_net_long",
        name=name,
        category="positioning",
        frequency="weekly",
        unit="contracts",
        source="CFTC",
        source_url=url,
        source_tier="official",
        data_nature="positioning",
        points=points,
        requires_key=False,
        access_cost="free",
    )
    return [envelope], [make_status("cftc.wti", name, "ok" if points else "empty", latest_observation=envelope["latest_observation"], records=len(points), source_url=url)]


def _proxied_url(settings, target_url: str) -> str:
    if not settings.oil_proxy_url:
        return target_url
    return f"{settings.oil_proxy_url}?url={quote(target_url, safe='')}"


def fetch_yahoo_market(settings, *, offline: bool = False) -> tuple[list[dict], list[dict]]:
    statuses: list[dict] = []
    series: list[dict] = []
    if offline:
        return series, [make_status("yahoo", "Yahoo Finance", "skipped_offline", source_url="https://query1.finance.yahoo.com")]
    for key, (symbol, name) in YAHOO_MARKET_SYMBOLS.items():
        target = f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol)}?range=5d&interval=5m"
        result = fetch_text(_proxied_url(settings, target), timeout=settings.timeout_seconds)
        if not result.ok:
            statuses.append(make_status(f"yahoo.{key}", name, "error", error=result.error or result.text[:300], source_url=target))
            continue
        payload = result.json()
        chart = (payload.get("chart", {}).get("result") or [{}])[0]
        timestamps = chart.get("timestamp") or []
        quote_data = ((chart.get("indicators", {}) or {}).get("quote") or [{}])[0]
        closes = quote_data.get("close") or []
        points = []
        for ts, close in zip(timestamps, closes):
            if close is None:
                continue
            points.append({"date": datetime.utcfromtimestamp(int(ts)).isoformat() + "Z", "value": float(close)})
        envelope = make_series(
            series_id=f"yahoo.{key}",
            name=name,
            category="price",
            frequency="intraday",
            unit="usd_per_bbl",
            source="Yahoo Finance",
            source_url=target,
            source_tier="market_free",
            data_nature="market_price",
            points=points,
            requires_key=False,
            access_cost="free_unofficial",
            is_proxy=bool(settings.oil_proxy_url),
        )
        series.append(envelope)
        statuses.append(make_status(f"yahoo.{key}", name, "ok" if points else "empty", latest_observation=envelope["latest_observation"], records=len(points), source_url=target))
    return series, statuses


def fetch_google_news(settings, *, offline: bool = False) -> tuple[list[dict], list[dict]]:
    source_url = "https://news.google.com/rss/search"
    if offline:
        return [], [make_status("news.google", "Google News RSS", "skipped_offline", source_url=source_url)]
    events = []
    statuses = []
    for key, query in NEWS_QUERIES.items():
        url = f"{source_url}?{urlencode({'q': query, 'hl': 'en-US', 'gl': 'US', 'ceid': 'US:en'})}"
        result = fetch_text(url, timeout=settings.timeout_seconds)
        if not result.ok:
            statuses.append(make_status(f"news.google.{key}", f"Google News {key}", "error", error=result.error or result.text[:300], source_url=url))
            continue
        root = ElementTree.fromstring(result.text)
        count = 0
        for item in root.findall("./channel/item"):
            title = item.findtext("title") or ""
            link = item.findtext("link") or ""
            pub_date = item.findtext("pubDate") or ""
            source = item.findtext("source") or "Google News"
            published_at = pub_date
            try:
                published_at = parsedate_to_datetime(pub_date).isoformat()
            except (TypeError, ValueError):
                pass
            events.append(
                {
                    "id": f"google.{key}.{abs(hash(link or title))}",
                    "type": "news",
                    "category": key,
                    "title": title,
                    "source": source,
                    "url": link,
                    "published_at": published_at,
                    "data_nature": "news",
                    "ingested_at": utc_now(),
                }
            )
            count += 1
        statuses.append(make_status(f"news.google.{key}", f"Google News {key}", "ok" if count else "empty", records=count, source_url=url))
    return events, statuses


def fetch_polymarket(settings, *, offline: bool = False) -> tuple[list[dict], list[dict]]:
    url = "https://gamma-api.polymarket.com/events/keyset?closed=false&limit=8&tag_slug=oil"
    if offline:
        return [], [make_status("polymarket.oil", "Polymarket Oil Markets", "skipped_offline", source_url=url)]
    result = fetch_text(url, timeout=settings.timeout_seconds)
    if not result.ok:
        return [], [make_status("polymarket.oil", "Polymarket Oil Markets", "degraded", error=result.error or result.text[:300], source_url=url)]
    payload = result.json()
    raw_events = payload.get("events", []) if isinstance(payload, dict) else []
    events = []
    for event in raw_events:
        events.append(
            {
                "id": f"polymarket.{event.get('id') or event.get('slug')}",
                "type": "prediction_market",
                "question": event.get("title") or event.get("slug"),
                "url": f"https://polymarket.com/event/{event.get('slug')}" if event.get("slug") else "https://polymarket.com/",
                "category": "oil",
                "data_nature": "prediction_market",
                "ingested_at": utc_now(),
            }
        )
    return events, [make_status("polymarket.oil", "Polymarket Oil Markets", "ok" if events else "empty", records=len(events), source_url=url)]


def fetch_oott(settings, *, offline: bool = False) -> tuple[list[dict], list[dict]]:
    url = "https://raw.githubusercontent.com/oil-dashboard/oil-dashboard/main/data/oott.json"
    if offline:
        return [], [make_status("oott.snapshot", "OOTT Static Snapshot", "skipped_offline", source_url=url)]
    result = fetch_text(url, timeout=settings.timeout_seconds)
    if not result.ok:
        return [], [make_status("oott.snapshot", "OOTT Static Snapshot", "degraded", error=result.error or result.text[:300], source_url=url)]
    rows = json.loads(result.text)
    events = []
    for row in rows[:100]:
        events.append(
            {
                "id": f"oott.{row.get('id')}",
                "type": "opinion",
                "author": row.get("username"),
                "text": row.get("text"),
                "url": row.get("url"),
                "published_at": row.get("createdAt"),
                "data_nature": "opinion",
                "ingested_at": utc_now(),
            }
        )
    return events, [make_status("oott.snapshot", "OOTT Static Snapshot", "ok" if events else "empty", records=len(events), source_url=url)]


def fetch_portwatch(settings, *, offline: bool = False) -> tuple[list[dict], list[dict]]:
    base = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query"
    chokepoints = {
        "hormuz": ("chokepoint6", "Strait of Hormuz"),
        "bab_el_mandeb": ("chokepoint4", "Bab el-Mandeb"),
        "suez": ("chokepoint1", "Suez Canal"),
        "malacca": ("chokepoint5", "Malacca Strait"),
    }
    if offline:
        return [], [make_status("portwatch", "IMF PortWatch", "skipped_offline", source_url=base)]
    statuses = []
    series = []
    for key, (port_id, name) in chokepoints.items():
        url = add_query(
            base,
            {
                "where": f"portid='{port_id}'",
                "outFields": "date,n_tanker,n_total,capacity_tanker,capacity",
                "returnGeometry": "false",
                "f": "json",
                "resultRecordCount": 120,
                "orderByFields": "date asc",
            },
        )
        result = fetch_text(url, timeout=settings.timeout_seconds)
        if not result.ok:
            statuses.append(make_status(f"portwatch.{key}", name, "error", error=result.error or result.text[:300], source_url=url))
            continue
        rows = result.json().get("features", [])
        points = []
        for row in rows:
            attrs = row.get("attributes", {})
            if attrs.get("date") and attrs.get("n_tanker") is not None:
                points.append({"date": str(attrs["date"]), "value": float(attrs["n_tanker"])})
        points.sort(key=lambda item: item["date"])
        envelope = make_series(
            series_id=f"portwatch.{key}.tankers",
            name=f"{name} Tanker Transits",
            category="shipping",
            frequency="daily",
            unit="vessels",
            source="IMF PortWatch",
            source_url=base,
            source_tier="official_proxy",
            data_nature="proxy",
            points=points,
            requires_key=False,
            access_cost="free",
            is_proxy=True,
        )
        series.append(envelope)
        statuses.append(make_status(f"portwatch.{key}", name, "ok" if points else "empty", latest_observation=envelope["latest_observation"], records=len(points), source_url=url))
    return series, statuses
