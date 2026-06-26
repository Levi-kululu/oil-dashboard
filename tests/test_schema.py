import unittest

from etl.inventory.eia import classify_eia_error, eia_points
from etl.schema import make_series, make_status


class SchemaTests(unittest.TestCase):
    def test_make_series_contains_required_metadata(self):
        series = make_series(
            series_id="eia.test",
            name="Test",
            category="inventory",
            frequency="weekly",
            unit="kbbl",
            source="EIA",
            source_url="https://example.com",
            source_tier="official",
            data_nature="fact",
            points=[{"date": "2026-01-01", "value": 1.0}],
            requires_key=True,
            access_cost="free_key",
        )

        for key in [
            "source",
            "source_url",
            "source_tier",
            "data_nature",
            "unit",
            "frequency",
            "is_forecast",
            "is_proxy",
            "latest_observation",
            "updated_at",
        ]:
            self.assertIn(key, series)
        self.assertEqual(series["latest_observation"], "2026-01-01")

    def test_make_status_records_key_requirement(self):
        status = make_status("eia", "EIA", "missing_key", requires_key=True, access_cost="free_key")

        self.assertEqual(status["status"], "missing_key")
        self.assertTrue(status["requires_key"])

    def test_eia_points_sorts_and_marks_future_months(self):
        payload = {
            "response": {
                "data": [
                    {"period": "2027-01", "value": "102"},
                    {"period": "2025-01", "value": "100"},
                    {"period": "2026-01", "value": None},
                ]
            }
        }

        points = eia_points(payload, monthly_forecast_flags=True)

        self.assertEqual([point["date"] for point in points], ["2025-01", "2027-01"])
        self.assertTrue(points[-1]["is_forecast"])

    def test_eia_error_classification(self):
        self.assertEqual(classify_eia_error(403, "invalid api key", "HTTP 403"), "auth_error")
        self.assertEqual(classify_eia_error(429, "", "HTTP 429"), "degraded")


if __name__ == "__main__":
    unittest.main()

