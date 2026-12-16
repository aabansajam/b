import unittest
from unittest.mock import patch

from analysis import calculate_technical_indicators, technical_signal


class TechnicalIndicatorTests(unittest.TestCase):
    def test_unavailable_history_keeps_indicators_null(self):
        result = calculate_technical_indicators([])
        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["rsi"])
        self.assertIsNone(result["macd"]["macd"])

    def test_indicators_use_observed_history(self):
        rows = [
            {"date": "2026-03-11", "close": 100 + i, "volume": 1000 + i * 10}
            for i in range(70)
        ]
        result = calculate_technical_indicators(rows)
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["last_observation_date"], "2026-03-11")
        self.assertAlmostEqual(result["sma20"], sum(150 + i for i in range(20)) / 20)
        self.assertEqual(result["rsi"], 100.0)
        self.assertIsNotNone(result["macd"]["histogram"])
        self.assertGreater(result["bollinger"]["upper"], result["bollinger"]["middle"])
        self.assertEqual(result["support_resistance_60d"]["support_observation"], 110)
        self.assertEqual(result["support_resistance_60d"]["resistance_observation"], 169)

    def test_adapter_does_not_create_indicators_without_history(self):
        with patch("analysis.get_history", return_value=[]):
            result = technical_signal("ABC.NS")
        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["sma20"])
        self.assertEqual(result["symbol"], "ABC.NS")
        self.assertIn("unofficial", result["source"])


if __name__ == "__main__":
    unittest.main()
