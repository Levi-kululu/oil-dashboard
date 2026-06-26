from __future__ import annotations

from datetime import date
from typing import Any

from etl import config
from etl.http import add_query, fetch_text
from etl.io import slugify, write_json
from etl.schema import make_series, make_status

from .catalog import InventorySeriesSpec, all_inventory_specs


def eia_series_url(external_id: str) -> str:
    return f"https://api.eia.gov/v2/seriesid/{external_id}"


def _current_month() -> str:
    today = date.today()
    return f"{today.year:04d}-{today.month:02d}"


def _is_future_month(period: str) -> bool:
    return len(period) == 7 and period > _current_month()


def eia_points(payload: dict[str, Any], *, monthly_forecast_flags: bool = False) -> list[dict[str, Any]]:
    rows = payload.get("response", {}).get("data", [])
    points: list[dict[str, Any]] = []
    for row in rows:
        value = row.get("value")
        period = row.get("period")
        if period is None or value in (None, ""):
            continue
        try:
            point: dict[str, Any] = {"date": str(period), "value": float(value)}
        except (TypeError, ValueError):
            continue
        if monthly_forecast_flags:
            point["is_forecast"] = _is_future_month(point["date"])
        points.append(point)
    return sorted(points, key=lambda item: item["date"])


def classify_eia_error(status_code: int | None, text: str, error: str | None) -> str:
    lowered = f"{error or ''} {text}".lower()
    if status_code in {401, 403} or "api key" in lowered or "apikey" in lowered or "invalid key" in lowered:
        return "auth_error"
    if status_code == 429 or "rate limit" in lowered or "too many requests" in lowered:
        return "degraded"
    return "degraded"


def fetch_inventory_eia_series(settings, *, offline: bool = False) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    statuses: list[dict[str, Any]] = []
    series_items: list[dict[str, Any]] = []
    specs = all_inventory_specs()

    if not settings.eia_api_key:
        statuses.append(make_status("eia.inventory", "EIA Inventory Series", "missing_key", requires_key=True, access_cost="free_key"))
        return series_items, statuses
    if offline:
        statuses.append(make_status("eia.inventory", "EIA Inventory Series", "skipped_offline", requires_key=True, access_cost="free_key"))
        return series_items, statuses

    for spec in specs:
        params = {"api_key": settings.eia_api_key}
        if settings.data_start_date:
            params["start"] = settings.data_start_date
        url = add_query(eia_series_url(spec.external_id), params)
        result = fetch_text(url, timeout=settings.timeout_seconds)
        if not result.ok:
            statuses.append(
                make_status(
                    spec.series_id,
                    spec.name,
                    classify_eia_error(result.status_code, result.text, result.error),
                    requires_key=True,
                    access_cost="free_key",
                    error=result.error or result.text[:300],
                    source_url=result.url,
                )
            )
            continue

        payload = result.json()
        write_json(config.DATA_DIR / "raw" / "eia" / f"{slugify(spec.series_id)}.json", payload)
        points = eia_points(payload, monthly_forecast_flags=spec.frequency == "monthly" and spec.is_forecast)
        envelope = make_series(
            series_id=spec.series_id,
            name=spec.name,
            category=spec.category,
            frequency=spec.frequency,
            unit=spec.unit,
            source="EIA",
            source_url=eia_series_url(spec.external_id),
            source_tier=spec.source_tier,
            data_nature=spec.data_nature,
            points=points,
            requires_key=True,
            access_cost="free_key",
            is_estimate=spec.data_nature in {"official_estimate", "official_estimate_or_forecast"},
            is_forecast=spec.is_forecast,
            is_proxy=spec.is_proxy,
        )
        series_items.append(envelope)
        statuses.append(
            make_status(
                spec.series_id,
                spec.name,
                "ok" if points else "empty",
                requires_key=True,
                access_cost="free_key",
                latest_observation=envelope["latest_observation"],
                records=len(points),
                source_url=envelope["source_url"],
            )
        )

    return series_items, statuses
