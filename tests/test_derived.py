import unittest

from etl.derived import add_inventory_metrics, compute_supply_demand_balance


class DerivedMetricTests(unittest.TestCase):
    def test_inventory_metrics_add_change_yoy_and_seasonal_fields(self):
        series = {
            "series_id": "eia.us_crude_commercial_stocks",
            "name": "US Commercial Crude Oil Stocks",
            "category": "inventory",
            "frequency": "weekly",
            "unit": "kbbl",
            "source": "EIA",
            "source_url": "https://example.com",
            "source_tier": "official",
            "data_nature": "fact",
            "is_forecast": False,
            "is_proxy": False,
            "points": [
                {"date": "2020-01-03", "value": 410.0},
                {"date": "2021-01-08", "value": 405.0},
                {"date": "2022-01-07", "value": 402.0},
                {"date": "2023-01-06", "value": 398.0},
                {"date": "2024-01-05", "value": 395.0},
                {"date": "2025-01-03", "value": 400.0},
                {"date": "2025-01-10", "value": 390.0},
                {"date": "2026-01-02", "value": 380.0},
            ],
        }

        result = add_inventory_metrics(series)

        self.assertEqual(result["series_id"], "eia.us_crude_commercial_stocks.metrics")
        self.assertEqual(result["data_nature"], "derived")
        self.assertEqual(result["points"][6]["change"], -10.0)
        self.assertIn("change_4w_avg", result["points"][-1])
        self.assertIn("yoy_change", result["points"][-1])
        self.assertIn("seasonal_5y_avg", result["points"][-1])
        self.assertIn("seasonal_percentile", result["points"][-1])

    def test_supply_demand_balance_matches_dates_only_and_preserves_forecast_flag(self):
        series_by_id = {
            "eia.world_liquids_supply": {
                "points": [{"date": "2026-01", "value": 103.0, "is_forecast": False}, {"date": "2026-02", "value": 104.0, "is_forecast": True}]
            },
            "eia.world_liquids_demand": {
                "points": [{"date": "2026-01", "value": 102.5}, {"date": "2026-03", "value": 105.0}]
            },
        }

        result = compute_supply_demand_balance(series_by_id)

        self.assertIsNotNone(result)
        self.assertEqual(result["points"], [{"date": "2026-01", "value": 0.5, "is_forecast": False}])
        self.assertTrue(result["is_forecast"])


if __name__ == "__main__":
    unittest.main()

