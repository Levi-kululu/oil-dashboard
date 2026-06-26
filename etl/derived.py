from __future__ import annotations

from datetime import date
from statistics import mean
from typing import Any

from .schema import utc_now


def _parse_date(value: str) -> date | None:
    try:
        if len(value) == 7:
            return date.fromisoformat(value + "-01")
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def _seasonal_values(points: list[dict[str, Any]], parsed: date, *, lookback_years: int = 5) -> list[float]:
    values = []
    target_week = parsed.isocalendar().week
    for point in points:
        point_date = _parse_date(point["date"])
        if not point_date:
            continue
        year_gap = parsed.year - point_date.year
        if 1 <= year_gap <= lookback_years and point_date.isocalendar().week == target_week:
            values.append(float(point["value"]))
    return values


def _prior_year_value(points: list[dict[str, Any]], parsed: date) -> float | None:
    target_week = parsed.isocalendar().week
    target_year = parsed.year - 1
    candidates = []
    for point in points:
        point_date = _parse_date(point["date"])
        if point_date and point_date.year == target_year and point_date.isocalendar().week == target_week:
            candidates.append((abs(point_date.timetuple().tm_yday - parsed.timetuple().tm_yday), float(point["value"])))
    if not candidates:
        return None
    return sorted(candidates, key=lambda item: item[0])[0][1]


def _percentile(value: float, values: list[float]) -> float | None:
    if not values:
        return None
    below_or_equal = sum(1 for item in values if item <= value)
    return round(below_or_equal / len(values) * 100, 1)


def add_inventory_metrics(series: dict[str, Any]) -> dict[str, Any]:
    points = series.get("points", [])
    enriched = []

    for index, point in enumerate(points):
        item = dict(point)
        value = point["value"]
        if index > 0:
            previous = points[index - 1]["value"]
            item["change"] = round(value - previous, 3)
            item["change_pct"] = round((value - previous) / previous * 100, 3) if previous else None
        if index >= 4:
            changes = []
            for offset in range(index - 3, index + 1):
                changes.append(points[offset]["value"] - points[offset - 1]["value"])
            item["change_4w_avg"] = round(mean(changes), 3)
        parsed = _parse_date(point["date"])
        if parsed:
            prior_value = _prior_year_value(points, parsed)
            if prior_value is not None:
                item["yoy_change"] = round(value - prior_value, 3)
                item["yoy_change_pct"] = round((value - prior_value) / prior_value * 100, 3) if prior_value else None
            week_values = _seasonal_values(points, parsed)
            if week_values:
                seasonal_avg = mean(week_values)
                item["seasonal_5y_min"] = round(min(week_values), 3)
                item["seasonal_5y_max"] = round(max(week_values), 3)
                item["seasonal_5y_avg"] = round(seasonal_avg, 3)
                item["seasonal_deviation"] = round(value - seasonal_avg, 3)
                item["seasonal_percentile"] = _percentile(value, week_values)
        enriched.append(item)

    result = dict(series)
    result["points"] = enriched
    result["data_nature"] = "derived"
    result["series_id"] = series["series_id"] + ".metrics"
    result["name"] = series["name"] + " Metrics"
    result["updated_at"] = utc_now()
    return result


def compute_supply_demand_balance(series_by_id: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    supply = series_by_id.get("eia.world_liquids_supply")
    demand = series_by_id.get("eia.world_liquids_demand")
    if not supply or not demand:
        return None
    demand_by_date = {p["date"]: p["value"] for p in demand.get("points", [])}
    points = []
    for point in supply.get("points", []):
        demand_value = demand_by_date.get(point["date"])
        if demand_value is None:
            continue
        points.append({"date": point["date"], "value": round(point["value"] - demand_value, 4), "is_forecast": bool(point.get("is_forecast"))})
    return {
        "series_id": "derived.world_liquids_supply_demand_balance",
        "name": "World Liquid Fuels Supply-Demand Balance",
        "category": "inventory",
        "frequency": "monthly",
        "unit": "mbd",
        "source": "EIA STEO derived",
        "source_url": "https://api.eia.gov/v2/seriesid/STEO.PAPR_WORLD.M",
        "source_tier": "official_derived",
        "data_nature": "derived",
        "is_estimate": True,
        "is_forecast": True,
        "is_proxy": False,
        "requires_key": True,
        "access_cost": "free_key",
        "latest_observation": points[-1]["date"] if points else None,
        "updated_at": utc_now(),
        "points": points,
    }
