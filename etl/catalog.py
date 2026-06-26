from __future__ import annotations


EIA_SERIES = {
    "us_crude_commercial_stocks": {
        "external_id": "PET.WCESTUS1.W",
        "name": "US Commercial Crude Oil Stocks",
        "category": "inventory",
        "frequency": "weekly",
        "unit": "kbbl",
        "data_nature": "fact",
        "is_forecast": False,
        "is_proxy": False,
    },
    "cushing_stocks": {
        "external_id": "PET.W_EPC0_SAX_YCUOK_MBBL.W",
        "name": "Cushing Crude Oil Stocks",
        "category": "inventory",
        "frequency": "weekly",
        "unit": "kbbl",
        "data_nature": "fact",
        "is_forecast": False,
        "is_proxy": False,
    },
    "us_gasoline_stocks": {
        "external_id": "PET.WGTSTUS1.W",
        "name": "US Total Motor Gasoline Stocks",
        "category": "inventory",
        "frequency": "weekly",
        "unit": "kbbl",
        "data_nature": "fact",
        "is_forecast": False,
        "is_proxy": False,
    },
    "us_distillate_stocks": {
        "external_id": "PET.WDISTUS1.W",
        "name": "US Distillate Fuel Oil Stocks",
        "category": "inventory",
        "frequency": "weekly",
        "unit": "kbbl",
        "data_nature": "fact",
        "is_forecast": False,
        "is_proxy": False,
    },
    "us_spr": {
        "external_id": "PET.WCSSTUS1.W",
        "name": "US Strategic Petroleum Reserve",
        "category": "inventory",
        "frequency": "weekly",
        "unit": "kbbl",
        "data_nature": "fact",
        "is_forecast": False,
        "is_proxy": False,
    },
    "us_crude_production": {
        "external_id": "PET.WCRFPUS2.W",
        "name": "US Field Production of Crude Oil",
        "category": "supply",
        "frequency": "weekly",
        "unit": "kbd",
        "data_nature": "fact",
        "is_forecast": False,
        "is_proxy": False,
    },
    "us_refinery_utilization": {
        "external_id": "PET.WPULEUS3.W",
        "name": "US Refinery Utilization",
        "category": "refining",
        "frequency": "weekly",
        "unit": "pct",
        "data_nature": "fact",
        "is_forecast": False,
        "is_proxy": False,
    },
    "us_crude_net_imports": {
        "external_id": "PET.WCRNTUS2.W",
        "name": "US Crude Oil Net Imports",
        "category": "trade",
        "frequency": "weekly",
        "unit": "kbd",
        "data_nature": "fact",
        "is_forecast": False,
        "is_proxy": False,
    },
    "us_gasoline_product_supplied": {
        "external_id": "PET.WGFUPUS2.W",
        "name": "US Gasoline Product Supplied",
        "category": "demand",
        "frequency": "weekly",
        "unit": "kbd",
        "data_nature": "official_estimate",
        "is_forecast": False,
        "is_proxy": False,
    },
    "us_distillate_product_supplied": {
        "external_id": "PET.WDIUPUS2.W",
        "name": "US Distillate Product Supplied",
        "category": "demand",
        "frequency": "weekly",
        "unit": "kbd",
        "data_nature": "official_estimate",
        "is_forecast": False,
        "is_proxy": False,
    },
    "wti_spot_eia": {
        "external_id": "PET.RWTC.D",
        "name": "WTI Spot Price",
        "category": "price",
        "frequency": "daily",
        "unit": "usd_per_bbl",
        "data_nature": "market_price",
        "is_forecast": False,
        "is_proxy": False,
    },
    "brent_spot_eia": {
        "external_id": "PET.RBRTE.D",
        "name": "Brent Spot Price",
        "category": "price",
        "frequency": "daily",
        "unit": "usd_per_bbl",
        "data_nature": "market_price",
        "is_forecast": False,
        "is_proxy": False,
    },
}


STEO_SERIES = {
    "world_liquids_supply": ("STEO.PAPR_WORLD.M", "World Liquid Fuels Supply", "supply"),
    "world_liquids_demand": ("STEO.PATC_WORLD.M", "World Liquid Fuels Demand", "demand"),
    "opec_liquids_supply": ("STEO.PAPR_OPEC.M", "OPEC Liquid Fuels Supply", "supply"),
    "non_opec_liquids_supply": ("STEO.PAPR_NONOPEC.M", "Non-OPEC Liquid Fuels Supply", "supply"),
    "us_liquids_supply_monthly": ("STEO.PAPR_US.M", "US Liquid Fuels Supply", "supply"),
    "us_liquids_demand_monthly": ("STEO.PATC_US.M", "US Liquid Fuels Demand", "demand"),
    "oecd_demand": ("STEO.PATC_OECD.M", "OECD Liquid Fuels Demand", "demand"),
    "non_oecd_demand": ("STEO.PATC_NON_OECD.M", "Non-OECD Liquid Fuels Demand", "demand"),
    "oecd_europe_demand": ("STEO.PATC_OECD_EUROPE.M", "OECD Europe Liquid Fuels Demand", "demand"),
    "us_commercial_stocks_monthly": ("STEO.PASC_US.M", "US Commercial Stocks Monthly", "inventory"),
    "us_oil_rigs": ("STEO.CORIPUS.M", "US Oil Rigs", "supply"),
}


FRED_SERIES = {
    "wti_spot_fred": ("DCOILWTICO", "WTI Spot Price", "price", "usd_per_bbl"),
    "brent_spot_fred": ("DCOILBRENTEU", "Brent Spot Price", "price", "usd_per_bbl"),
    "dxy_broad": ("DTWEXBGS", "Broad Trade Weighted US Dollar Index", "macro", "index"),
    "us_10y_real_rate": ("DFII10", "10-Year TIPS Real Yield", "macro", "pct"),
    "ovx": ("OVXCLS", "CBOE Crude Oil Volatility Index", "risk", "index"),
    "gasoline_nyharbor": ("DGASNYH", "NY Harbor Gasoline Spot Price", "refining", "usd_per_gal"),
    "heating_oil_nyharbor": ("DHOILNYH", "NY Harbor Heating Oil Spot Price", "refining", "usd_per_gal"),
}


EIA_INTL_COUNTRIES = {
    "saudi_crude_production": ("SAU", "Saudi Arabia Crude Oil Production"),
    "russia_crude_production": ("RUS", "Russia Crude Oil Production"),
    "iraq_crude_production": ("IRQ", "Iraq Crude Oil Production"),
    "iran_crude_production": ("IRN", "Iran Crude Oil Production"),
    "uae_crude_production": ("ARE", "United Arab Emirates Crude Oil Production"),
    "kuwait_crude_production": ("KWT", "Kuwait Crude Oil Production"),
    "canada_crude_production": ("CAN", "Canada Crude Oil Production"),
    "brazil_crude_production": ("BRA", "Brazil Crude Oil Production"),
    "norway_crude_production": ("NOR", "Norway Crude Oil Production"),
    "guyana_crude_production": ("GUY", "Guyana Crude Oil Production"),
    "china_crude_production": ("CHN", "China Crude Oil Production"),
    "india_crude_production": ("IND", "India Crude Oil Production"),
}


YAHOO_MARKET_SYMBOLS = {
    "wti_realtime": ("CL=F", "WTI Front-Month Futures"),
    "brent_realtime": ("BZ=F", "Brent Front-Month Futures"),
}


NEWS_QUERIES = {
    "iran_hormuz": "Iran Strait of Hormuz sanctions tanker oil when:14d",
    "oil_market": "Brent OR WTI OR OPEC crude oil when:7d",
    "refinery_tanker": "refinery tanker sanctions oil market when:7d",
}
