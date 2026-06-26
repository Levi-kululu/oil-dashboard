from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def make_status(
    source_id: str,
    name: str,
    status: str,
    *,
    requires_key: bool = False,
    access_cost: str = "free",
    latest_observation: str | None = None,
    records: int = 0,
    error: str | None = None,
    source_url: str | None = None,
) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "name": name,
        "status": status,
        "requires_key": requires_key,
        "access_cost": access_cost,
        "latest_observation": latest_observation,
        "records": records,
        "error": error,
        "source_url": source_url,
        "tested_at": utc_now(),
    }


def make_series(
    *,
    series_id: str,
    name: str,
    category: str,
    frequency: str,
    unit: str,
    source: str,
    source_url: str,
    source_tier: str,
    data_nature: str,
    points: list[dict[str, Any]],
    requires_key: bool,
    access_cost: str,
    is_estimate: bool = False,
    is_forecast: bool = False,
    is_proxy: bool = False,
) -> dict[str, Any]:
    latest = points[-1]["date"] if points else None
    return {
        "series_id": series_id,
        "name": name,
        "category": category,
        "frequency": frequency,
        "unit": unit,
        "source": source,
        "source_url": source_url,
        "source_tier": source_tier,
        "data_nature": data_nature,
        "is_estimate": is_estimate,
        "is_forecast": is_forecast,
        "is_proxy": is_proxy,
        "requires_key": requires_key,
        "access_cost": access_cost,
        "latest_observation": latest,
        "updated_at": utc_now(),
        "points": points,
    }
