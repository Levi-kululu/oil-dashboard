from __future__ import annotations

import argparse
import json
from datetime import date
from typing import Any

from etl import config
from etl.derived import add_inventory_metrics, compute_supply_demand_balance
from etl.io import slugify, write_json
from etl.schema import make_status, utc_now

from .catalog import INVENTORY_FACT_SERIES_IDS, SNAPSHOT_CARD_SERIES_IDS
from .eia import fetch_inventory_eia_series
from .wpsr import build_wpsr_snapshot


def _write_series(series_items: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    for item in series_items:
        by_id[item["series_id"]] = item
        write_json(config.DATA_DIR / "normalized" / "series" / f"{slugify(item['series_id'])}.json", item)
    return by_id


def _latest_point(series: dict[str, Any] | None) -> dict[str, Any] | None:
    if not series or not series.get("points"):
        return None
    point = series["points"][-1]
    keys = [
        "date",
        "value",
        "change",
        "change_pct",
        "change_4w_avg",
        "yoy_change",
        "yoy_change_pct",
        "seasonal_5y_min",
        "seasonal_5y_max",
        "seasonal_5y_avg",
        "seasonal_deviation",
        "seasonal_percentile",
        "is_forecast",
    ]
    metrics = {key: point.get(key) for key in keys if key in point}
    return {
        "series_id": series["series_id"],
        "name": series["name"],
        "category": series["category"],
        "unit": series["unit"],
        "frequency": series["frequency"],
        "source": series["source"],
        "source_url": series["source_url"],
        "source_tier": series["source_tier"],
        "data_nature": series["data_nature"],
        "is_forecast": series["is_forecast"],
        "is_proxy": series["is_proxy"],
        "latest_observation": series["latest_observation"],
        "metrics": metrics,
    }


def _status_summary(statuses: list[dict[str, Any]]) -> dict[str, Any]:
    counts: dict[str, int] = {}
    for status in statuses:
        counts[status["status"]] = counts.get(status["status"], 0) + 1
    if not statuses:
        overall = "empty"
    elif any(item["status"] in {"missing_key", "auth_error"} for item in statuses):
        overall = "blocked"
    elif any(item["status"] in {"degraded", "empty", "missing", "error"} for item in statuses):
        overall = "degraded"
    else:
        overall = "ok"
    return {"overall": overall, "counts": counts}


def _days_lag(latest_observation: str | None) -> int | None:
    if not latest_observation:
        return None
    try:
        observed = date.fromisoformat(latest_observation[:10])
    except ValueError:
        return None
    return (date.today() - observed).days


def _add_lag_to_statuses(statuses: list[dict[str, Any]]) -> list[dict[str, Any]]:
    enriched = []
    for item in statuses:
        status = dict(item)
        status["lag_days"] = _days_lag(status.get("latest_observation"))
        enriched.append(status)
    return enriched


def _write_inventory_snapshot(series_by_id: dict[str, dict[str, Any]], statuses: list[dict[str, Any]], wpsr: dict[str, Any] | None = None) -> dict[str, Any]:
    cards = [_latest_point(series_by_id.get(series_id)) for series_id in SNAPSHOT_CARD_SERIES_IDS]
    context_ids = (
        "eia.us_crude_production",
        "eia.us_refinery_utilization",
        "eia.us_crude_net_imports",
        "eia.us_gasoline_product_supplied",
        "eia.us_distillate_product_supplied",
    )
    steo_ids = (
        "eia.world_liquids_supply",
        "eia.world_liquids_demand",
        "eia.opec_liquids_supply",
        "eia.non_opec_liquids_supply",
        "eia.us_commercial_stocks_monthly",
        "derived.world_liquids_supply_demand_balance",
    )
    payload = {
        "as_of": utc_now(),
        "status": _status_summary(statuses),
        "latest_eia_week": series_by_id.get("eia.us_crude_commercial_stocks", {}).get("latest_observation"),
        "cards": [item for item in cards if item],
        "context": [item for item in (_latest_point(series_by_id.get(series_id)) for series_id in context_ids) if item],
        "steo": [item for item in (_latest_point(series_by_id.get(series_id)) for series_id in steo_ids) if item],
        "wpsr": wpsr or {
            "status": "missing",
            "release_date": None,
            "week_ending": None,
            "source_pdf": None,
            "key_sentences": [],
            "error": "WPSR PDF not parsed.",
        },
        "chart_series": {
            "commercial_crude": "data/normalized/series/eia.us_crude_commercial_stocks.metrics.json",
            "cushing": "data/normalized/series/eia.cushing_stocks.metrics.json",
            "products": [
                "data/normalized/series/eia.us_gasoline_stocks.metrics.json",
                "data/normalized/series/eia.us_distillate_stocks.metrics.json",
            ],
            "world_balance": "data/normalized/series/derived.world_liquids_supply_demand_balance.json",
        },
    }
    write_json(config.DATA_DIR / "normalized" / "snapshots" / "inventory.json", payload)
    return payload


def _write_inventory_web_bundle(snapshot: dict[str, Any], series_by_id: dict[str, dict[str, Any]]) -> None:
    bundle: dict[str, Any] = {
        "data/normalized/snapshots/inventory.json": snapshot,
    }
    for series_id, series in series_by_id.items():
        bundle[f"data/normalized/series/{slugify(series_id)}.json"] = series
    target = config.DATA_DIR.parent / "web" / "inventory-data.js"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        "globalThis.INVENTORY_DATA_BUNDLE = "
        + json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )


def run(*, offline: bool = False) -> dict[str, Any]:
    config.ensure_data_dirs()
    settings = config.get_settings()
    statuses: list[dict[str, Any]] = []
    series_items: list[dict[str, Any]] = []
    wpsr, wpsr_status = build_wpsr_snapshot(settings)
    statuses.append(wpsr_status)

    fetched_series, fetched_statuses = fetch_inventory_eia_series(settings, offline=offline)
    series_items.extend(fetched_series)
    statuses.extend(fetched_statuses)

    by_id = {item["series_id"]: item for item in series_items}
    for series_id in INVENTORY_FACT_SERIES_IDS:
        if series_id in by_id:
            metrics = add_inventory_metrics(by_id[series_id])
            series_items.append(metrics)
            by_id[metrics["series_id"]] = metrics

    balance = compute_supply_demand_balance(by_id)
    if balance:
        series_items.append(balance)
        by_id[balance["series_id"]] = balance
        statuses.append(make_status("derived.world_liquids_supply_demand_balance", balance["name"], "ok" if balance["points"] else "empty", latest_observation=balance["latest_observation"], records=len(balance["points"]), source_url=balance["source_url"]))

    series_by_id = _write_series(series_items)
    quality_statuses = _add_lag_to_statuses(statuses)
    snapshot = _write_inventory_snapshot(series_by_id, quality_statuses, wpsr)
    _write_inventory_web_bundle(snapshot, series_by_id)
    write_json(config.DATA_DIR / "quality" / "source_status.json", {"as_of": utc_now(), "sources": quality_statuses})

    manifest = {
        "as_of": utc_now(),
        "module": "inventory",
        "offline": offline,
        "series_count": len(series_items),
        "status_count": len(quality_statuses),
        "outputs": {
            "raw": "data/raw/eia/*.json",
            "series": "data/normalized/series/*.json",
            "inventory_snapshot": "data/normalized/snapshots/inventory.json",
            "inventory_web_bundle": "web/inventory-data.js",
            "quality": "data/quality/source_status.json",
        },
    }
    write_json(config.DATA_DIR / "manifest.json", manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Run inventory-first crude oil dashboard ETL")
    parser.add_argument("--offline", action="store_true", help="Skip external calls and write source statuses only")
    args = parser.parse_args()
    manifest = run(offline=args.offline)
    print(f"Inventory ETL complete: {manifest['series_count']} series, {manifest['status_count']} statuses")


if __name__ == "__main__":
    main()
