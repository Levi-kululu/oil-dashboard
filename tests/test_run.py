import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from etl import config
from etl.inventory import run as inventory_run


class InventoryRunTests(unittest.TestCase):
    def test_missing_key_writes_quality_and_empty_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            settings = SimpleNamespace(eia_api_key="", timeout_seconds=1, data_start_date="2016-01-01")
            with patch.object(config, "DATA_DIR", data_dir), patch.object(config, "get_settings", return_value=settings):
                manifest = inventory_run.run()

            self.assertEqual(manifest["series_count"], 0)
            self.assertTrue((data_dir / "quality" / "source_status.json").exists())
            self.assertTrue((data_dir / "normalized" / "snapshots" / "inventory.json").exists())

    def test_fixture_run_writes_series_snapshot_and_quality(self):
        payloads = {
            "PET.WCESTUS1.W": {"response": {"data": [{"period": "2025-01-03", "value": "400"}, {"period": "2026-01-02", "value": "380"}]}},
            "PET.W_EPC0_SAX_YCUOK_MBBL.W": {"response": {"data": [{"period": "2026-01-02", "value": "35"}]}},
            "PET.WGTSTUS1.W": {"response": {"data": [{"period": "2026-01-02", "value": "220"}]}},
            "PET.WDISTUS1.W": {"response": {"data": [{"period": "2026-01-02", "value": "115"}]}},
            "PET.WCSSTUS1.W": {"response": {"data": [{"period": "2026-01-02", "value": "360"}]}},
            "PET.WCRFPUS2.W": {"response": {"data": [{"period": "2026-01-02", "value": "13200"}]}},
            "PET.WPULEUS3.W": {"response": {"data": [{"period": "2026-01-02", "value": "91"}]}},
            "PET.WCRNTUS2.W": {"response": {"data": [{"period": "2026-01-02", "value": "2500"}]}},
            "PET.WGFUPUS2.W": {"response": {"data": [{"period": "2026-01-02", "value": "8900"}]}},
            "PET.WDIUPUS2.W": {"response": {"data": [{"period": "2026-01-02", "value": "3900"}]}},
            "STEO.PAPR_WORLD.M": {"response": {"data": [{"period": "2026-01", "value": "104"}]}},
            "STEO.PATC_WORLD.M": {"response": {"data": [{"period": "2026-01", "value": "103.5"}]}},
            "STEO.PAPR_OPEC.M": {"response": {"data": [{"period": "2026-01", "value": "34"}]}},
            "STEO.PAPR_NONOPEC.M": {"response": {"data": [{"period": "2026-01", "value": "70"}]}},
            "STEO.PASC_US.M": {"response": {"data": [{"period": "2026-01", "value": "1200"}]}},
        }

        def fake_fetch_text(url, timeout=20):
            external_id = url.split("/seriesid/", 1)[1].split("?", 1)[0]
            return SimpleNamespace(ok=True, status_code=200, url=url, text="", error=None, json=lambda: payloads[external_id])

        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            settings = SimpleNamespace(eia_api_key="test", timeout_seconds=1, data_start_date="2016-01-01")
            with patch.object(config, "DATA_DIR", data_dir), patch.object(config, "get_settings", return_value=settings), patch("etl.inventory.eia.fetch_text", fake_fetch_text):
                manifest = inventory_run.run()

            self.assertGreater(manifest["series_count"], 0)
            self.assertTrue((data_dir / "raw" / "eia" / "eia.us_crude_commercial_stocks.json").exists())
            self.assertTrue((data_dir / "normalized" / "series" / "derived.world_liquids_supply_demand_balance.json").exists())
            self.assertTrue((data_dir / "normalized" / "snapshots" / "inventory.json").exists())
            self.assertTrue((data_dir.parent / "web" / "inventory-data.js").exists())
            self.assertIn("globalThis.INVENTORY_DATA_BUNDLE", (data_dir.parent / "web" / "inventory-data.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
