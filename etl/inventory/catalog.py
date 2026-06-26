from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class InventorySeriesSpec:
    series_id: str
    external_id: str
    name: str
    category: str
    frequency: str
    unit: str
    data_nature: str
    source_tier: str
    is_forecast: bool = False
    is_proxy: bool = False


WEEKLY_EIA_SERIES: tuple[InventorySeriesSpec, ...] = (
    InventorySeriesSpec("eia.us_crude_commercial_stocks", "PET.WCESTUS1.W", "US Commercial Crude Oil Stocks", "inventory", "weekly", "kbbl", "fact", "official"),
    InventorySeriesSpec("eia.cushing_stocks", "PET.W_EPC0_SAX_YCUOK_MBBL.W", "Cushing Crude Oil Stocks", "inventory", "weekly", "kbbl", "fact", "official"),
    InventorySeriesSpec("eia.us_gasoline_stocks", "PET.WGTSTUS1.W", "US Total Motor Gasoline Stocks", "inventory", "weekly", "kbbl", "fact", "official"),
    InventorySeriesSpec("eia.us_distillate_stocks", "PET.WDISTUS1.W", "US Distillate Fuel Oil Stocks", "inventory", "weekly", "kbbl", "fact", "official"),
    InventorySeriesSpec("eia.us_spr", "PET.WCSSTUS1.W", "US Strategic Petroleum Reserve", "inventory", "weekly", "kbbl", "fact", "official"),
    InventorySeriesSpec("eia.us_crude_production", "PET.WCRFPUS2.W", "US Field Production of Crude Oil", "supply", "weekly", "kbd", "fact", "official"),
    InventorySeriesSpec("eia.us_refinery_utilization", "PET.WPULEUS3.W", "US Refinery Utilization", "refining", "weekly", "pct", "fact", "official"),
    InventorySeriesSpec("eia.us_crude_net_imports", "PET.WCRNTUS2.W", "US Crude Oil Net Imports", "trade", "weekly", "kbd", "fact", "official"),
    InventorySeriesSpec("eia.us_gasoline_product_supplied", "PET.WGFUPUS2.W", "US Gasoline Product Supplied", "demand", "weekly", "kbd", "official_estimate", "official"),
    InventorySeriesSpec("eia.us_distillate_product_supplied", "PET.WDIUPUS2.W", "US Distillate Product Supplied", "demand", "weekly", "kbd", "official_estimate", "official"),
)


STEO_EIA_SERIES: tuple[InventorySeriesSpec, ...] = (
    InventorySeriesSpec("eia.world_liquids_supply", "STEO.PAPR_WORLD.M", "World Liquid Fuels Supply", "supply", "monthly", "mbd", "official_estimate_or_forecast", "official_forecast", True),
    InventorySeriesSpec("eia.world_liquids_demand", "STEO.PATC_WORLD.M", "World Liquid Fuels Demand", "demand", "monthly", "mbd", "official_estimate_or_forecast", "official_forecast", True),
    InventorySeriesSpec("eia.opec_liquids_supply", "STEO.PAPR_OPEC.M", "OPEC Liquid Fuels Supply", "supply", "monthly", "mbd", "official_estimate_or_forecast", "official_forecast", True),
    InventorySeriesSpec("eia.non_opec_liquids_supply", "STEO.PAPR_NONOPEC.M", "Non-OPEC Liquid Fuels Supply", "supply", "monthly", "mbd", "official_estimate_or_forecast", "official_forecast", True),
    InventorySeriesSpec("eia.us_commercial_stocks_monthly", "STEO.PASC_US.M", "US Commercial Stocks Monthly", "inventory", "monthly", "mbbl", "official_estimate_or_forecast", "official_forecast", True),
)


INVENTORY_FACT_SERIES_IDS = {
    "eia.us_crude_commercial_stocks",
    "eia.cushing_stocks",
    "eia.us_gasoline_stocks",
    "eia.us_distillate_stocks",
    "eia.us_spr",
}


SNAPSHOT_CARD_SERIES_IDS = (
    "eia.us_crude_commercial_stocks.metrics",
    "eia.cushing_stocks.metrics",
    "eia.us_gasoline_stocks.metrics",
    "eia.us_distillate_stocks.metrics",
    "eia.us_spr.metrics",
)


def all_inventory_specs() -> tuple[InventorySeriesSpec, ...]:
    return WEEKLY_EIA_SERIES + STEO_EIA_SERIES

