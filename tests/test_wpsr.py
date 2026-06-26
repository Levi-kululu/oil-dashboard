from pathlib import Path
import unittest

from etl.inventory.wpsr import parse_wpsr_pdf


class WpsrPdfTests(unittest.TestCase):
    def _desktop_reports(self) -> list[Path]:
        desktop = Path.home() / "Desktop"
        expected = {"6.5", "6.12", "6.19"}
        reports = []
        for path in desktop.glob("wpsrall*.pdf"):
            name = path.name
            if any(token in name for token in expected):
                reports.append(path)
        return sorted(reports)

    def test_historical_wpsr_reports_extract_official_sentences(self):
        reports = self._desktop_reports()
        if len(reports) < 3:
            self.skipTest("Historical WPSR PDFs are not available on the Desktop.")

        required_topics = {"refinery", "crude_inventory", "gasoline", "distillate", "demand"}
        for report in reports:
            with self.subTest(report=report.name):
                data = parse_wpsr_pdf(report)
                topics = {item["topic"] for item in data["key_sentences"]}

                self.assertEqual(data["status"], "ok")
                self.assertRegex(data["release_date"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertRegex(data["week_ending"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertGreaterEqual(len(data["key_sentences"]), 5)
                self.assertTrue(required_topics.issubset(topics))

                for item in data["key_sentences"]:
                    self.assertIn(item["signal"], {"bullish", "bearish", "mixed", "neutral"})
                    self.assertNotIn("万桶", item["source_text"])
                    self.assertNotIn("偏利", item["source_text"])
                    self.assertTrue(item["interpretation"])
                    self.assertTrue(item["table_ref"])

    def test_latest_priority_keeps_price_sentence_in_top_seven(self):
        reports = self._desktop_reports()
        if not reports:
            self.skipTest("Historical WPSR PDFs are not available on the Desktop.")

        latest = max(reports, key=lambda path: parse_wpsr_pdf(path).get("week_ending") or "")
        data = parse_wpsr_pdf(latest)
        topics = [item["topic"] for item in data["key_sentences"]]

        self.assertLessEqual(len(topics), 7)
        self.assertIn("price", topics)
        self.assertNotIn("trade", topics)


if __name__ == "__main__":
    unittest.main()
